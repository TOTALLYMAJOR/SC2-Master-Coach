from threading import Event
import json
import pytest
from types import SimpleNamespace

from render_queue import RenderQueue, QueueError
from test_master_intel_m0 import local_client, _clip_case
import master_intel as api
import match_video as mv
import capture_checkpoint as cp
import play_guard

CASE = "d" * 16
KEY = "a" * 32


def finished(queue):
    thread = queue.thread
    if thread:
        thread.join(8)
        assert not thread.is_alive()


def test_queued_requests_survive_exit_deduplicate_and_revalidate(tmp_path, monkeypatch):
    initial = RenderQueue(tmp_path, lambda *_: pytest.fail("not running"))
    monkeypatch.setattr(initial, "_start", lambda: None)
    first = initial.submit("match", CASE, "2", KEY)
    assert initial.submit("match", CASE, "2", KEY)["id"] == first["id"]
    second = initial.submit("lesson", CASE, "2", "c" * 32)
    assert initial.cancel(second["id"])
    assert not initial.cancel(second["id"])
    assert not initial.cancel("old")
    calls = []
    waits = []

    def wait(cancel, notify):
        notify("waiting for game exit")
        waits.append(queue.snapshot(first["id"])["phase"])
        return not cancel.is_set()

    def render(item, report):
        calls.append(item)
        report("player", completed=len(calls) * 100, total=400)
        if len(calls) < 3:
            raise play_guard.CapturePaused("Another game started")

    queue = RenderQueue(tmp_path, render, wait)
    queue.resume()
    finished(queue)
    assert waits == ["paused"] * 3
    assert len(calls) == 3 and all(c["id"] == first["id"] for c in calls)
    assert queue.snapshot(first["id"])["phase"] == "ready"
    assert json.loads(queue.path.read_text())["pending"] == []
    assert not RenderQueue(tmp_path, render).snapshot()


def test_untrusted_queue_cannot_supply_paths_or_instructions(tmp_path):
    q = RenderQueue(tmp_path, lambda *_: pytest.fail("must not launch"))
    for values in [("match","../escape","1",KEY), ("unknown",CASE,"1",KEY),
                   ("match",CASE,"0",KEY), ("lesson",CASE,"1","tmp/other")]:
        with pytest.raises(QueueError):
            q.submit(*values)
    q.path.write_text(json.dumps({"version":1, "pending":[{
        "id":"b"*32,"case_id":CASE,"key":KEY,"player_pid":"1","kind":"match","file":"custom"}]}))
    with pytest.raises(QueueError):
        RenderQueue(tmp_path, lambda *_: pytest.fail("must not launch"))


def test_cancel_while_blocked_and_during_render_keeps_other_work(tmp_path):
    blocked, release = Event(), Event()
    calls = []
    def run(item, report):
        calls.append(item["key"])
        if item["key"] == KEY:
            blocked.set()
            assert release.wait(5)
            play_guard.launch_options((640,480))  # Cancel is checked before any OS access
    queue = RenderQueue(tmp_path, run, lambda *_: False)
    one = queue.submit("lesson", CASE, "1", KEY)
    assert blocked.wait(5)
    two = queue.submit("lesson", CASE, "1", "b"*32)
    assert queue.cancel(one["id"])
    release.set()
    finished(queue)
    assert calls == [KEY, "b"*32]
    assert queue.snapshot(one["id"])["phase"] == "cancelled"
    assert queue.snapshot(two["id"])["phase"] == "ready"


def test_lesson_job_uses_current_selection_and_no_game_while_waiting(local_client, tmp_path, monkeypatch):
    url, _ = _clip_case(local_client, tmp_path)
    detail = local_client.get(url).get_json()
    pid, lesson = detail["selected_player_pid"], detail["learning"]["lesson_moment"]
    base = url + "/clips/" + lesson["key"]
    payload = {"player_pid":pid, "background":True}
    monkeypatch.setattr(api,"app_data_root",lambda:tmp_path)
    monkeypatch.setattr(api,"_game_open",lambda:True)
    blocked, resume = Event(), Event()
    def wait(cancel, notify):
        notify("Waiting for gameplay")
        blocked.set()
        return resume.wait(8) and not cancel.is_set()
    with local_client.application.app_context():
        q = api._video_queue()
        q.wait = wait
    job = local_client.post(base,json=payload).get_json()["job"]
    assert blocked.wait(6)
    assert local_client.get("/api/intel/video-jobs").get_json()["jobs"][0]["phase"] == "paused"
    assert local_client.post(base,json=payload).get_json()["job"]["id"] == job["id"]
    assert local_client.post("/api/intel/video-jobs/" + "0"*32 + "/cancel").status_code == 409
    assert local_client.post(base,json={**payload,"player_pid":"99"}).status_code == 409
    monkeypatch.setattr(api,"_case_player_selection",lambda _: {"selected_player_pid":"99"})
    resume.set()
    finished(q)
    assert q.snapshot(job["id"])["phase"] == "failed"
    assert not json.loads(q.path.read_text())["pending"]


def test_read_only_lookup_preserves_queued_work(local_client, tmp_path, monkeypatch):
    url, _ = _clip_case(local_client,tmp_path)
    data = local_client.get(url).get_json()
    pid = data["selected_player_pid"]
    spec = data["learning"]["full_match"]
    root = tmp_path/"volume"
    root.mkdir()
    monkeypatch.setattr(api,"app_data_root",lambda:tmp_path)
    monkeypatch.setattr(mv,"folder",lambda *args,**kwargs:root)
    monkeypatch.setattr(mv.shutil,"disk_usage",lambda _:SimpleNamespace(free=2**40))
    store = cp.Partial(tmp_path,root,spec,pid,lambda:None)
    job = store.load()
    job.update(identity=("fixture",),frames=[],endings=[],player=1)
    job["work"],job["movie"] = store.streams(job)
    player = store.directory/"player.dat"
    job["work"].write(b"fixture")
    job["player_index"] = [(0,7,"a"*64)]
    store.save(job)
    job["files"].close()
    assert store.path.is_file() and player.is_file()
    result = local_client.post(url+"/matches/"+spec["key"],json={"player_pid":pid, "saved_only":True})
    assert result.status_code == 409 and store.path.exists() and player.read_bytes() == b"fixture"


@pytest.mark.parametrize("permanent", [False,True])
def test_queue_completion_write_failure_is_visible(tmp_path, monkeypatch, permanent):
    started, release = Event(), Event()
    def render(item, report):
        started.set()
        assert release.wait(6)
    q = RenderQueue(tmp_path,render)
    one = q.submit("match","a"*16,"1",KEY)
    assert started.wait(5)
    two = q.submit("match","b"*16,"1","e"*32)
    save = q._save
    failures = []
    def flaky():
        if permanent or not failures:
            failures.append(True)
            raise OSError("Storage full")
        save()
    monkeypatch.setattr(q,"_save",flaky)
    release.set()
    finished(q)
    assert q.snapshot(two["id"])["phase"] == q.snapshot(one["id"])["phase"] == ("failed" if permanent else "ready")
    assert bool(json.loads(q.path.read_text())["pending"]) == permanent


def fake_render(out, job):
    from hashlib import sha256
    loops = list(range(2,17,2))
    (out/"views.mjpg").write_bytes(b"A"*len(loops))
    return dict(loops=loops,frame_index=[(i,1,sha256(b"A").hexdigest()) for i in range(len(loops))],
                actual_game_render=True,player_id=2,game_duration_loops=16,result_loop=16,first_camera_loop=1,
                head_trim_loops=2,width=1280,height=360,fps=8,loops_per_second=16,end_trimmed=False)


def private_volume(tmp_path, monkeypatch):
    volume = tmp_path/"video"
    volume.mkdir()
    monkeypatch.setattr(mv,"folder",lambda *args, **kwargs:volume)
    monkeypatch.setattr(mv.shutil,"disk_usage",lambda _:SimpleNamespace(free=2**40))
    return volume,dict(key="a"*32, duration_seconds=1, fps=8, loops_per_second=16)


def test_corrupt_cache_middle(tmp_path, monkeypatch):
    volume, spec = private_volume(tmp_path, monkeypatch)
    mv.prepare(tmp_path,spec,"2",fake_render)
    movie = volume/spec["key"]/"views.mjpg"
    movie.write_bytes(b"AAA!AAAA")
    with pytest.raises(mv.MatchUnavailable, match="frame changed"):
        mv.prepare(tmp_path,spec,"2",lambda *_:pytest.fail("unexpected capture"))


def test_cancel_during_commit(tmp_path,monkeypatch):
    volume, spec = private_volume(tmp_path, monkeypatch)
    before = mv._check_movie
    stage = Event()
    release = Event()
    def hold(*args):
        before(*args)
        stage.set()
        assert release.wait(4)
    monkeypatch.setattr(mv,"_check_movie",hold)
    q = RenderQueue(tmp_path,lambda *_:mv.prepare(tmp_path,spec,"2",fake_render))
    job = q.submit("match","a"*16,"2",spec["key"])
    assert stage.wait(2)
    worker=q.thread
    assert q.cancel(job["id"])
    release.set()
    worker.join(2)
    assert q.snapshot(job["id"])["phase"]=="cancelled"
    assert not (volume/spec["key"]/"views.mjpg").exists()



def test_stale_receipt_blocks_background(local_client,tmp_path,monkeypatch):
    volume, _ = private_volume(tmp_path,monkeypatch)
    monkeypatch.setattr(api,"app_data_root",lambda:tmp_path)
    url, _ = _clip_case(local_client,tmp_path)
    data=local_client.get(url).get_json()
    spec=data["learning"]["full_match"]
    payload={"player_pid":data["selected_player_pid"],"background":True}
    url=url+"/matches/"+spec["key"]
    monkeypatch.setattr(api,"_submit_video",lambda *_:({"ok":True},202))
    assert local_client.post(url,json=payload).status_code==202
    (tmp_path/("match-"+spec["key"]+".sha256")).write_text("e"*64,"ascii")
    for _ in range(2):
        result=local_client.post(url,json=payload)
        assert result.status_code==202


def test_replay_drift_after_rewind(local_client,tmp_path,monkeypatch):
    volume, _ = private_volume(tmp_path,monkeypatch)
    monkeypatch.setattr(api,"app_data_root",lambda:tmp_path)
    monkeypatch.setattr(api,"_game_open",lambda:False)
    url, _ = _clip_case(local_client,tmp_path)
    data=local_client.get(url).get_json()
    spec=data["learning"]["full_match"]
    pid=data["selected_player_pid"]
    def fake_engine(req, *,duration_seconds,fps,loops_per_second,progress,checkpoint):
        from hashlib import sha256
        last=round(duration_seconds*loops_per_second)
        loops=list(range(2,last,2))+[last]
        (req.output_dir/"views.mjpg").write_bytes(b"A"*len(loops))
        progress("observer",0,len(loops))
        assert req.replay_path.is_relative_to(tmp_path)
        req.replay_path.write_bytes(b"fixture changed after rewind")
        progress("observer",32,len(loops))
        progress("observer",len(loops),len(loops))
        return dict(loops=loops,frame_index=[(i,1,sha256(b"A").hexdigest()) for i in range(len(loops))],
                    actual_game_render=True,player_id=int(pid),game_duration_loops=last,result_loop=last,first_camera_loop=1,
                    head_trim_loops=2,width=1280,height=360,fps=fps,loops_per_second=loops_per_second,end_trimmed=False)
    monkeypatch.setattr(api.renderer,"capture_full_match",fake_engine)
    response=local_client.post(url+"/matches/"+spec["key"],json={"player_pid":pid})
    detail=local_client.get(url)
    assert detail.status_code == response.status_code == 409
    assert not (volume/spec["key"]).exists()


def test_saving_is_not_cancelable(tmp_path):
    saving, release = Event(), Event()
    def commit(item, report):
        play_guard.saving()
        saving.set()
        assert release.wait(3)
    q = RenderQueue(tmp_path, commit)
    job = q.submit("match", CASE, "1", KEY)
    assert saving.wait(3)
    assert not q.cancel(job["id"])
    release.set()
    finished(q)
    assert q.snapshot(job["id"])["phase"] == "ready"


def test_explicit_selection_enqueues_only_the_current_short_lesson(local_client, tmp_path, monkeypatch):
    url, _ = _clip_case(local_client, tmp_path)
    pid = "2"
    before = local_client.get(url).get_json()
    recorded = []
    monkeypatch.setattr(api, "_video_queue", lambda: SimpleNamespace(submit=lambda *args: recorded.append(args)))
    for payload, code in [(["2"],400), ({"player_pid":"9","prepare_lesson":True},400),
                          ({"player_pid":pid},200), ({"player_pid":pid,"prepare_lesson":"true"},200)]:
        assert local_client.post(url+"/player-selection", json=payload).status_code == code
    assert not recorded
    reply = local_client.post(url+"/player-selection", json={"player_pid":pid,"prepare_lesson":True})
    assert reply.status_code == 200
    assert recorded == [("lesson",url.split("/")[-1],pid,before["learning"]["lesson_moment"]["key"])]
    assert "_history" not in local_client.get("/api/intel/recent").get_json()["games"][0]


def test_incomplete_lesson_preserved_through_failure_and_replaced_only_after_success(local_client, tmp_path, monkeypatch):
    url, _ = _clip_case(local_client, tmp_path)
    data = local_client.get(url).get_json()
    lesson = data["learning"]["lesson_moment"]
    key = lesson["key"]
    root = api.case_directory(url.split("/")[-1])/"frames"
    target = root/("clip-"+key)
    target.mkdir(parents=True)
    (target/"clip.json").write_bytes(b"corrupted")
    (target/"000000.jpg").write_bytes(b"previous")
    payload = {"player_pid":data["selected_player_pid"]}
    endpoint = url+"/clips/"+key
    monkeypatch.setattr(api, "_game_open", lambda:False)
    def missing(*a,**kw):
        raise api.renderer.MissingReplayBuild(97563, "Untrusted detail")
    monkeypatch.setattr(api.renderer,"capture_replay_clip",missing)
    get_state = lambda: local_client.get("/api/intel/video-library").get_json()["games"][0]["state"]
    assert get_state() == "incomplete"
    assert local_client.post(endpoint,json={**payload,"saved_only":True}).status_code == 409
    failed = local_client.post(endpoint,json=payload)
    assert failed.status_code == 503 and "97563" in failed.get_json()["error"]
    assert "Untrusted" not in str(failed.get_json())
    assert (target/"000000.jpg").read_bytes() == b"previous"
    def render(req, *, start_loop, end_loop, fps, loops_per_second):
        loops = list(range(start_loop,end_loop,3))+[end_loop]
        for i in range(len(loops)):
            (req.output_dir/f"{i:06}.jpg").write_bytes(b"fixture")
        return dict(loops=loops,player_id=req.player_id,fps=fps,loops_per_second=loops_per_second,
                    width=1280,height=360,actual_game_render=True)
    monkeypatch.setattr(api.renderer,"capture_replay_clip",render)
    assert local_client.post(endpoint,json=payload).status_code == 200
    assert next(root.glob("incomplete-*/000000.jpg")).read_bytes() == b"previous"
    assert get_state() == "saved"
    assert local_client.post(endpoint,json={**payload,"saved_only":True}).status_code == 200
    (target/"000001.jpg").write_bytes(b"")
    assert get_state()=="incomplete"
