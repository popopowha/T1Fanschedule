#!/usr/bin/env python3
"""T1 / 선수 유튜브 최신 영상 목록을 RSS로 가져와 JSON으로 출력합니다.

사용: python3 -I scripts/fetch_videos.py > /tmp/videos.json
출력: [{id, vid, title, ch, chName, published, url, players}] (최근 DAYS일, 최신순)
네트워크는 curl을 씁니다(세션 프록시 설정을 그대로 따름).
"""
import json, subprocess, sys, datetime as dt
import xml.etree.ElementTree as ET

DAYS = 30
CHANNELS = [  # 확인된 공식 채널만
    ("t1", "T1", "UCJprx3bX49vNl6Bcw01Cwfg", []),
    ("faker", "T1 Faker", "UCpJw2H9KKqwCCGQKRh1Bf2w", ["페이커"]),
    ("keria", "T1 Keria", "UCYDg0_mq6Ik8V2nF72mfDPw", ["케리아"]),
]
NAMES = {
    "제우스": ["제우스", "Zeus", "우제"],
    "오너": ["오너", "Oner"],
    "페이커": ["페이커", "Faker", "상혁"],
    "페이즈": ["페이즈", "Peyz", "수환"],
    "케리아": ["케리아", "Keria", "민석"],
}
NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}


def fetch(cid):
    url = "https://www.youtube.com/feeds/videos.xml?channel_id=" + cid
    r = subprocess.run(["curl", "-sS", "-m", "30", "--fail", url], capture_output=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.decode(errors="ignore").strip() or "curl failed")
    return ET.fromstring(r.stdout)


def main():
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=DAYS)
    out, errors = {}, []
    for key, name, cid, base in CHANNELS:
        try:
            root = fetch(cid)
        except Exception as e:  # noqa
            errors.append(f"{name}: {e}")
            continue
        for en in root.findall("a:entry", NS):
            vid = en.findtext("yt:videoId", namespaces=NS)
            title = (en.findtext("a:title", namespaces=NS) or "").strip()
            pub = en.findtext("a:published", namespaces=NS)
            if not vid or not pub:
                continue
            when = dt.datetime.fromisoformat(pub.replace("Z", "+00:00"))
            if when < cutoff:
                continue
            pl = list(base)
            for p, keys in NAMES.items():
                if p not in pl and any(k.lower() in title.lower() for k in keys):
                    pl.append(p)
            out[vid] = {
                "id": vid, "vid": vid, "title": title, "ch": key, "chName": name,
                "published": when.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                "url": "https://www.youtube.com/watch?v=" + vid, "players": pl,
            }
    if errors:
        print("\n".join(errors), file=sys.stderr)
        if not out:
            sys.exit(1)
    json.dump(sorted(out.values(), key=lambda v: v["published"], reverse=True),
              sys.stdout, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
