import json
TEMPLATE = open(__file__.replace("report.py", "template.html"), encoding="utf-8").read()
def render(data):
    return TEMPLATE.replace("__DATA__", json.dumps(data, ensure_ascii=False))
