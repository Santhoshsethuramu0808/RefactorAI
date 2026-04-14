#!/usr/bin/env python3
"""
Watchdog Cron Script (flow.md v1.3.0)

Run this script every minute via cron to check for stuck reviews.

Crontab entry:
* * * * * cd /path/to/backend && python scripts/run_watchdog.py

Or use systemd timer:
/etc/systemd/system/refactorai-watchdog.service
/etc/systemd/system/refactorai-watchdog.timer
"""

import os
import sys

# Add parent directory to path so we can import backend modules
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dotenv import load_dotenv
load_dotenv(override=True)


def main():
    """Run the watchdog check"""
    from services.watchdog_service import run_watchdog_check

    print(f"🐕 Watchdog Service - {os.popen('date').read().strip()}")
    print("Checking for stuck code reviews...")

    try:
        results = run_watchdog_check(dry_run=False)

        print(f"\n📊 Results:")
        print(f"   Stuck reviews found: {results['stuck_count']}")
        print(f"   Reviews failed: {results.get('reviews_failed', 0)}")

        if results['reviews']:
            print(f"\n📋 Details:")
            for review in results['reviews']:
                print(f"   - {review['review_id']}: {review['action']}")

        print(f"\n✅ Watchdog check complete")
        return 0

    except Exception as e:
        print(f"\n❌ Watchdog check failed: {e}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
