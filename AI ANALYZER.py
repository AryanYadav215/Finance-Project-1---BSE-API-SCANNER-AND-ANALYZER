import json
import time
import os
import sys
import re
import requests
import io
from datetime import datetime

print("Checking dependencies...")
try:
    import requests

    print("✅ requests")
    import PyPDF2

    print("✅ PyPDF2")
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler

    print("✅ watchdog")
except ImportError as e:
    print(f"❌ Missing: pip install {e}")
    input("Press Enter to exit...")
    sys.exit(1)

print("\n✅ All dependencies loaded!\n")


class IntelligentBSEAnalyzer:
    def __init__(self):
        self.bse_data = None
        self.alerts = {}
        self.alert_history = set()
        self.data_file = 'bse_announcements.json'
        self.observer = None
        self.ollama_url = "http://localhost:11434/api/generate"
        self.model = "mistral"

        print("🤖 Connecting to Ollama AI...")
        if not self.test_ollama():
            print("\n❌ OLLAMA NOT RUNNING!")
            print("\n📋 Fix: Open terminal → ollama serve → Keep running")
            input("\nPress Enter to exit...")
            sys.exit(1)
        print("✅ Ollama AI connected!")

    def test_ollama(self):
        try:
            response = requests.post(
                self.ollama_url,
                json={"model": self.model, "prompt": "Say 'OK'", "stream": False},
                timeout=10
            )
            return response.status_code == 200
        except:
            return False

    def ask_ai(self, prompt, timeout=240):
        try:
            print(f"   🤖 Intelligent analysis with risk assessment (30-60 seconds)...")
            response = requests.post(
                self.ollama_url,
                json={"model": self.model, "prompt": prompt, "stream": False},
                timeout=timeout
            )
            if response.status_code == 200:
                return response.json().get('response', '')
            return None
        except Exception as e:
            print(f"   ❌ Error: {str(e)[:100]}")
            return None

    def load_bse_data(self, filename='bse_announcements.json'):
        try:
            if not os.path.exists(filename):
                print(f"⚠️  File not found: {filename}")
                return False
            with open(filename, 'r', encoding='utf-8') as f:
                data = json.load(f)
                self.bse_data = data
                print(f"✅ Loaded: {data['total_announcements']} announcements")
                return True
        except Exception as e:
            print(f"❌ Error: {e}")
            return False

    def start_file_monitoring(self):
        class FileChangeHandler(FileSystemEventHandler):
            def __init__(self, assistant):
                self.assistant = assistant

            def on_modified(self, event):
                if not event.is_directory and 'bse_announcements.json' in event.src_path:
                    print(f"\n📂 Data updated")
                    time.sleep(1)
                    self.assistant.load_bse_data()
                    self.assistant.check_alerts()

        try:
            self.observer = Observer()
            self.observer.schedule(FileChangeHandler(self), path='.', recursive=False)
            self.observer.start()
            print(f"👁️  Auto-monitoring enabled")
        except:
            pass

    def stop_file_monitoring(self):
        try:
            if self.observer:
                self.observer.stop()
                self.observer.join()
        except:
            pass

    def download_pdf(self, pdf_url):
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Referer': 'https://www.bseindia.com/'
            }
            r = requests.get(pdf_url, headers=headers, timeout=20)
            r.raise_for_status()
            return io.BytesIO(r.content)
        except:
            return None

    def extract_pdf_text(self, pdf_url):
        try:
            pdf_file = self.download_pdf(pdf_url)
            if not pdf_file:
                return None
            reader = PyPDF2.PdfReader(pdf_file)
            text = ""
            for page in reader.pages[:15]:
                text += page.extract_text() + "\n"
            return text
        except:
            return None

    def search_company(self, company_query):
        if not self.bse_data:
            return []
        company_query = company_query.lower().strip()
        matches = []
        for ann in self.bse_data['announcements']:
            name = ann.get('SLONGNAME', '').lower()
            code = str(ann.get('SCRIP_CD', '')).lower()
            if company_query in name or company_query == code:
                matches.append(ann)
        return matches

    def analyze_announcement(self, announcement):
        """INTELLIGENT ANALYSIS WITH CRITICAL THINKING ON RISKS"""
        company = announcement.get('SLONGNAME', 'Unknown')
        category = announcement.get('CATEGORYNAME', 'N/A')
        subject = announcement.get('NEWSSUB', 'N/A')
        date_time = announcement.get('NEWS_DT', 'N/A')
        scrip_code = announcement.get('SCRIP_CD', 'N/A')
        pdf_url = announcement.get('PDF_URL')

        pdf_text = ""
        if pdf_url and pdf_url != "None":
            print(f"   📄 Extracting PDF...")
            pdf_text = self.extract_pdf_text(pdf_url)
            if pdf_text:
                print(f"   ✅ Extracted {len(pdf_text)} characters")

        prompt_text = pdf_text[:10000] if pdf_text else ""

        # INTELLIGENT PROMPT WITH CRITICAL RISK ANALYSIS
        ai_prompt = f"""You are a senior equity analyst with critical thinking skills. Analyze this announcement comprehensively AND think critically about risks and opportunities.

COMPANY: {company}
TICKER: {scrip_code}
CATEGORY: {category}
DATE: {date_time}
SUBJECT: {subject}

FULL CONTENT:
{prompt_text}

CRITICAL INSTRUCTIONS:
1. Extract EVERY metric and data point (financial, operational, strategic)
2. Organize professionally with clear sections
3. ONLY include sections where data exists - skip empty sections entirely
4. THINK CRITICALLY: Identify risks even if not explicitly mentioned by management
5. ANALYZE: Look for red flags, inconsistencies, concerning trends in the numbers

RESPOND IN THIS EXACT STRUCTURE:

🏢 COMPANY OVERVIEW (skip if not mentioned):
[Company name, executives, business focus]

💰 FINANCIAL PERFORMANCE:
[Extract ALL: Revenue, EBITDA, margins, volumes, EPS, dividend - with YoY/QoQ]
[Include product mix, segment breakdowns, any financial data mentioned]

⚙️ OPERATIONAL METRICS (skip if not mentioned):
[Costs per unit, energy mix, capacity utilization, efficiency metrics]

🧱 CAPACITY EXPANSION / CAPEX (skip if not mentioned):
[Projects, timelines, CAPEX by year, targets]

🧾 BALANCE SHEET & DEBT (skip if not mentioned):
[Debt levels, leverage ratios, cost of borrowing]

🏦 POLICY & REGULATORY IMPACT (skip if not mentioned):
[Policy changes, regulatory impacts, quantified effects]

🌱 SUSTAINABILITY & ENERGY (skip if not mentioned):
[Green initiatives, renewable targets, energy transition]

👥 MANAGEMENT & GOVERNANCE (skip if not mentioned):
[Leadership changes, compensation updates, governance]

🔍 MARKET & INDUSTRY OUTLOOK (skip if not mentioned):
[Industry trends, demand outlook, pricing environment]

🧮 KEY INVESTOR TAKEAWAYS:
[3-5 most important insights from the announcement]

⚠️ RISKS & CONCERNS - THINK CRITICALLY:
CRITICAL INSTRUCTION: DO NOT just list what management mentioned. THINK and analyze:
- What risks does the DATA reveal (even if not explicitly stated)?
- Are margins declining? Is debt rising? Are costs increasing faster than revenue?
- Is CAPEX too aggressive relative to cash flow?
- Are there warning signs in volume growth, pricing power, or market share?
- Look for: leverage risk, execution risk, competitive pressure, cost inflation, demand weakness
- Identify both MENTIONED risks AND risks you INFER from analyzing the numbers

List ALL risks - both explicit and implicit:
[Explicitly mentioned risks/challenges]
[INFERRED risks based on data analysis - margins, debt, costs, competition]
[Red flags or concerning trends you notice in the metrics]

✅ POSITIVES & STRENGTHS:
[What's working well, competitive advantages, positive surprises]

🛡️ RISK MITIGATION (if mentioned):
[How is management addressing the risks? Any mitigation plans?]

📈 TRADING SIGNAL:
[BUY/SELL/HOLD with specific data-driven reasoning]

💡 BOTTOM LINE:
[2-3 sentence smart summary with balanced view of opportunities AND risks]

REMEMBER:
- Extract EVERY data point available
- Skip sections with no data
- THINK CRITICALLY about risks - don't just parrot management
- Analyze the numbers for warning signs
- Be comprehensive but concise
"""

        print(f"\n   🤖 AI analyzing with critical thinking...")
        ai_analysis = self.ask_ai(ai_prompt, timeout=240)

        if not ai_analysis:
            ai_analysis = "AI analysis unavailable - Try again or check Ollama."

        analysis = f"""
{'=' * 110}
📊 INTELLIGENT ANALYSIS - {company.upper()}
{'=' * 110}

Company: {company} | Ticker: {scrip_code} | Date: {date_time}
Category: {category}
Subject: {subject}

{'=' * 110}
{ai_analysis}
{'=' * 110}

📄 PDF Link: {pdf_url if pdf_url else 'Not available'}

{'=' * 110}
"""
        return analysis

    def add_alert(self, company):
        self.alerts[company.lower()] = True
        print(f"🔔 Alert set for '{company}'")

    def remove_alert(self, company):
        if company.lower() in self.alerts:
            del self.alerts[company.lower()]
            print(f"🔕 Alert removed")
        else:
            print(f"⚠️  No alert")

    def check_alerts(self):
        if not self.alerts:
            return
        for company in list(self.alerts.keys()):
            matches = self.search_company(company)
            for ann in matches:
                ann_id = f"{ann.get('SCRIP_CD')}_{ann.get('NEWS_DT')}"
                if ann_id not in self.alert_history:
                    self.alert_history.add(ann_id)
                    print(f"\n🚨 ALERT: {ann.get('SLONGNAME')}")
                    print(self.analyze_announcement(ann))

    def show_help(self):
        print("\n" + "=" * 110)
        print("🧠 INTELLIGENT BSE ANALYZER - With Critical Risk Analysis")
        print("=" * 110)
        print("\nCOMMANDS:")
        print("  analyze <company>    - Comprehensive analysis with intelligent risk assessment")
        print("  <company>            - Quick search")
        print("  how many today       - Total announcements")
        print("  list companies       - All companies")
        print("  alert <company>      - Real-time alert")
        print("  remove <company>     - Remove alert")
        print("  list alerts          - Show alerts")
        print("  refresh              - Reload data")
        print("  quit                 - Exit")
        print("\nFEATURES:")
        print("  🧠 THINKS critically - identifies hidden risks from data")
        print("  📊 Extracts ALL metrics comprehensively")
        print("  ⚠️  Analyzes margins, debt, costs for red flags")
        print("  🎯 Infers risks even if management doesn't mention them")
        print("  ✅ Balanced view of opportunities AND risks")
        print("  🆓 100% FREE, unlimited")
        print("=" * 110 + "\n")

    def interactive_mode(self):
        self.start_file_monitoring()
        print("\n" + "=" * 110)
        print("🧠 INTELLIGENT BSE ANALYZER")
        print("=" * 110)
        print("Comprehensive analysis with CRITICAL THINKING on risks")
        print("Type 'help' for commands")
        print("=" * 110 + "\n")

        try:
            while True:
                cmd = input("You: ").strip()
                if not cmd:
                    continue

                if cmd.lower() in ['quit', 'exit']:
                    print("\nGoodbye!")
                    break
                elif cmd.lower() in ['help', '?']:
                    self.show_help()
                elif cmd.lower() in ['how many today', 'count']:
                    if self.bse_data:
                        total = self.bse_data['total_announcements']
                        companies = set([a.get('SLONGNAME') for a in self.bse_data['announcements']])
                        print(f"\n📊 Total: {total} | Companies: {len(companies)}\n")
                elif cmd.lower() in ['list companies', 'companies']:
                    if self.bse_data:
                        companies = {}
                        for ann in self.bse_data['announcements']:
                            c = ann.get('SLONGNAME')
                            if c:
                                companies[c] = companies.get(c, 0) + 1
                        sorted_co = sorted(companies.items(), key=lambda x: x[1], reverse=True)
                        print(f"\n🏢 Companies ({len(sorted_co)}):")
                        for i, (c, cnt) in enumerate(sorted_co[:50], 1):
                            print(f"{i:3}. {c[:65]:65} ({cnt})")
                        if len(sorted_co) > 50:
                            print(f"... +{len(sorted_co) - 50} more")
                        print()
                elif cmd.lower().startswith('analyze '):
                    co = cmd[8:].strip()
                    matches = self.search_company(co)
                    if matches:
                        print(f"\n🧠 Analyzing {matches[0].get('SLONGNAME')} with critical thinking...")
                        for i, ann in enumerate(matches, 1):
                            if i > 1:
                                print(f"\n{'=' * 110}\n--- Announcement {i}/{len(matches)} ---\n")
                            print(self.analyze_announcement(ann))
                    else:
                        print(f"\n❌ Not found: '{co}'\n")
                elif cmd.lower().startswith('alert '):
                    self.add_alert(cmd[6:].strip())
                    print()
                elif cmd.lower().startswith('remove '):
                    self.remove_alert(cmd[7:].strip())
                    print()
                elif cmd.lower() in ['list alerts', 'alerts']:
                    if self.alerts:
                        print(f"\n🔔 Alerts: {', '.join(self.alerts.keys())}\n")
                    else:
                        print("\n📭 No alerts\n")
                elif cmd.lower() in ['refresh', 'reload']:
                    print("\n🔄 Refreshing...")
                    self.load_bse_data()
                    print()
                else:
                    matches = self.search_company(cmd)
                    if matches:
                        print(f"\n✅ Found {len(matches)} for {matches[0].get('SLONGNAME')}")
                        for ann in matches:
                            print(f"  • {ann.get('CATEGORYNAME')} | {ann.get('NEWS_DT')}")
                        print(f"\n💡 Try: analyze {cmd}\n")
                    else:
                        print(f"\n❌ Not found: '{cmd}'\n")

        except KeyboardInterrupt:
            print("\n\nGoodbye!")
        finally:
            self.stop_file_monitoring()


def main():
    print("\n" + "=" * 110)
    print("🧠 INTELLIGENT BSE ANALYZER")
    print("=" * 110)
    print("Comprehensive Analysis with CRITICAL RISK ASSESSMENT")
    print("Thinks beyond what management says - identifies hidden risks from data")
    print("100% FREE, No API costs, Unlimited analyses\n")

    try:
        analyzer = IntelligentBSEAnalyzer()
        print("📂 Loading data...")
        if not analyzer.load_bse_data():
            print("\n❌ No data file!")
            input("Press Enter...")
            return
        analyzer.interactive_mode()
    exce    pt Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        input("Press Enter...")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        input("Press Enter...")