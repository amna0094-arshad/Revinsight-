"""Scheduled runs via APScheduler.

    python -m revinsight.scheduler        # runs a report every Monday 08:00

Kept minimal on purpose — scheduling is orchestration glue, not the core of the
project. The same run_report() the CLI and UI use is triggered on a cron.
"""
from apscheduler.schedulers.blocking import BlockingScheduler
from .graph import run_report


def scheduled_job():
    result = run_report(trigger_type="scheduled", window_weeks=8)
    print(f"[scheduled] report #{result.get('report_id')} "
          f"groundedness={result.get('groundedness')}")


def main():
    sched = BlockingScheduler()
    sched.add_job(scheduled_job, "cron", day_of_week="mon", hour=8, minute=0)
    print("Scheduler started — weekly RevOps brief every Monday 08:00. Ctrl-C to stop.")
    try:
        sched.start()
    except (KeyboardInterrupt, SystemExit):
        print("Scheduler stopped.")


if __name__ == "__main__":
    main()
