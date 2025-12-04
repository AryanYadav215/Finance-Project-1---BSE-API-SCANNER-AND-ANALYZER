import requests
import json
from datetime import datetime
import time
import os


class BSEDataFetcher:
    def __init__(self):
        self.all_announcements = []
        self.last_updated = None

    def fetch_bse_announcements(self, from_date, to_date, page_no=1):
        """Fetch BSE corporate announcements from API"""

        url = 'https://api.bseindia.com/BseIndiaAPI/api/AnnSubCategoryGetData/w'

        headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Referer': 'https://www.bseindia.com/'
        }

        params = {
            'pageno': page_no,
            'strCat': '-1',
            'strPrevDate': from_date,
            'strScrip': '',
            'strSearch': 'P',
            'strToDate': to_date,
            'strType': 'C',
            'subcategory': ''
        }

        try:
            response = requests.get(url, headers=headers, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            if data and 'Table' in data and data['Table']:
                return data['Table']
            else:
                return []

        except Exception as e:
            print(f"Error fetching page {page_no}: {e}")
            return []

    def get_pdf_url(self, attachment_name):
        """Construct PDF URL from attachment filename"""
        if attachment_name and attachment_name not in ['N/A', '', None]:
            return f"https://www.bseindia.com/xml-data/corpfiling/AttachLive/{attachment_name}"
        return None

    def fetch_all_pages(self, from_date, to_date):
        """Fetch all pages of announcements"""
        all_data = []
        page = 1

        print(f"📥 Fetching announcements from {from_date} to {to_date}...")

        while True:
            print(f"   Page {page}...", end=" ")
            announcements = self.fetch_bse_announcements(from_date, to_date, page)

            if not announcements:
                print("Done!")
                break

            print(f"✓ ({len(announcements)} items)")
            all_data.extend(announcements)
            page += 1

            if page > 100:
                print("⚠️  Reached page limit")
                break

            time.sleep(0.5)

        return all_data

    def create_announcement_id(self, ann):
        """Create unique ID for each announcement"""
        return f"{ann.get('SCRIP_CD')}_{ann.get('NEWS_DT')}_{ann.get('ATTACHMENTNAME')}"

    def load_existing_data(self, filename):
        """Load existing announcements from file if it exists"""
        try:
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data.get('announcements', [])
        except FileNotFoundError:
            return []
        except Exception as e:
            print(f"⚠️  Error loading existing file: {e}")
            return []

    def merge_announcements(self, existing, new_announcements):
        """Merge new announcements with existing ones, avoiding duplicates"""

        existing_ids = {self.create_announcement_id(ann) for ann in existing}

        added_count = 0
        for ann in new_announcements:
            ann_id = self.create_announcement_id(ann)
            if ann_id not in existing_ids:
                existing.append(ann)
                existing_ids.add(ann_id)
                added_count += 1

        return existing, added_count

    def update_data(self, from_date, to_date):
        """Fetch announcements and update files"""

        print(f"\n{'=' * 70}")
        print(f"🔄 Updating BSE Announcements Data")
        print(f"📅 Date Range: {from_date} to {to_date}")
        print(f"{'=' * 70}\n")

        new_announcements = self.fetch_all_pages(from_date, to_date)

        if not new_announcements:
            print("⚠️  No announcements found")
            return False

        for ann in new_announcements:
            ann['PDF_URL'] = self.get_pdf_url(ann.get('ATTACHMENTNAME'))
            ann['FETCH_TIME'] = datetime.now().isoformat()

        if from_date == to_date:
            base_filename = f"bse_announcements_{from_date}"
        else:
            base_filename = f"bse_announcements_{from_date}_to_{to_date}"

        json_filename = f"{base_filename}.json"
        csv_filename = f"{base_filename}.csv"

        existing_announcements = self.load_existing_data(json_filename)
        all_announcements, added_count = self.merge_announcements(existing_announcements, new_announcements)

        self.all_announcements = all_announcements
        self.last_updated = datetime.now().isoformat()

        self.save_to_json(json_filename)
        self.save_to_csv(csv_filename)
        self.save_to_json('bse_announcements.json')

        print(f"\n✅ Update complete!")
        print(f"📊 Total announcements: {len(all_announcements)}")
        print(f"🆕 New announcements added: {added_count}")
        print(f"⏰ Last updated: {self.last_updated}")

        return True

    def save_to_json(self, filename):
        """Save data to JSON file"""
        data = {
            'last_updated': self.last_updated,
            'total_announcements': len(self.all_announcements),
            'announcements': self.all_announcements
        }

        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        print(f"💾 Saved JSON: {filename}")

    def save_to_csv(self, filename):
        """Save data to CSV file"""
        try:
            import pandas as pd

            df = pd.DataFrame(self.all_announcements)

            columns_map = {
                'SLONGNAME': 'Company Name',
                'SCRIP_CD': 'Scrip Code',
                'CATEGORYNAME': 'Category',
                'SUBCATNAME': 'Sub-Category',
                'NEWSSUB': 'Subject',
                'NEWS_DT': 'Date & Time',
                'PDF_URL': 'PDF Link',
                'FETCH_TIME': 'Fetched At'
            }

            available_cols = [col for col in columns_map.keys() if col in df.columns]
            df_export = df[available_cols].rename(columns=columns_map)

            df_export.to_csv(filename, index=False, encoding='utf-8-sig')

            print(f"📊 Saved CSV: {filename}")

        except ImportError:
            print("⚠️  pandas not installed. Run: pip install pandas")
        except Exception as e:
            print(f"⚠️  Error saving CSV: {e}")

    def auto_update(self, from_date, to_date, interval_minutes):
        """Auto-update data at regular intervals"""

        print(f"\n🚀 Starting auto-update mode")
        print(f"📅 Date range: {from_date} to {to_date}")
        print(f"⏱️  Refresh every {interval_minutes} minutes")
        print(f"Press Ctrl+C to stop\n")

        try:
            while True:
                self.update_data(from_date, to_date)

                print(f"\n⏳ Next update in {interval_minutes} minutes...")
                time.sleep(interval_minutes * 60)

        except KeyboardInterrupt:
            print("\n\n🛑 Auto-update stopped")


def get_user_input():
    """Get date range and refresh interval from user"""

    print("\n" + "=" * 70)
    print("📊 BSE Announcements Data Fetcher")
    print("=" * 70)

    print("\n📅 Enter Date Range (Format: YYYYMMDD)")

    from_date = input("\n📍 From Date (press Enter for today): ").strip()
    if not from_date:
        from_date = datetime.now().strftime('%Y%m%d')
        print(f"   ✓ Using today: {from_date}")

    to_date = input("📍 To Date (press Enter for same date): ").strip()
    if not to_date:
        to_date = from_date
        print(f"   ✓ Using: {to_date}")

    print("\n⏱️  Auto-Refresh Interval")
    interval_input = input("Minutes between updates (default 5): ").strip()
    interval = int(interval_input) if interval_input else 5

    return from_date, to_date, interval


if __name__ == "__main__":
    from_date, to_date, interval_minutes = get_user_input()

    fetcher = BSEDataFetcher()

    print("\n" + "=" * 70)
    auto_refresh = input("Enable auto-refresh? (y/n, default y): ").strip().lower()

    if auto_refresh in ['', 'y', 'yes']:
        fetcher.auto_update(from_date, to_date, interval_minutes)
    else:
        fetcher.update_data(from_date, to_date)
        print("\n✅ Data fetched successfully!")
