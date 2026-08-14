import re, os, json
p='dashboard.html'
s=open(p,encoding='utf-8').read()
nav_match=re.search(r'<nav class="dashboard-nav">(.*?)</nav>',s,flags=re.S)
nav_html = nav_match.group(1) if nav_match else ''
hrefs = re.findall(r'href="([^"]+)"', nav_html)
hrefs = [h for h in hrefs if not h.startswith('http') and not h.startswith('#')]
main_html = ''
main_match = re.search(r'<main.*?>(.*?)</main>', s, flags=re.S)
main_html = main_match.group(1) if main_match else ''
# find links present in main tool-cards
present = re.findall(r'href="([^"]+)"', main_html)
missing_cards = [h for h in hrefs if h not in present]
missing_files = [h for h in hrefs if not os.path.exists(h)]
print(json.dumps({'hrefs':hrefs, 'missing_cards': missing_cards, 'missing_files': missing_files}, indent=2))
