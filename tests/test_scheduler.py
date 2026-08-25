import time

from mlflowx.scheduling import Scheduler


def test_scheduler_runs_function_multiple_times():
    count = {"n": 0}

    def inc():
        count["n"] += 1

    sch = Scheduler(0.05, inc)
    sch.start()
    time.sleep(0.16)
    sch.stop()
    assert count["n"] >= 2

