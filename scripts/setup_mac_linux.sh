#!/usr/bin/env bash
# macOS / Linux: 설치 + 매일 오후 1시 자동 실행 등록
# 사용법: 프로젝트 폴더에서  bash scripts/setup_mac_linux.sh
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"

[ -d .venv ] || python3 -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q -r requirements.txt
.venv/bin/python -m playwright install chromium
mkdir -p logs

if [[ "$(uname)" == "Darwin" ]]; then
  PLIST="$HOME/Library/LaunchAgents/com.blogauto.daily.plist"
  cat > "$PLIST" <<PL
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>Label</key><string>com.blogauto.daily</string>
  <key>ProgramArguments</key><array>
    <string>$ROOT/.venv/bin/python</string><string>-m</string><string>blogauto</string><string>run</string>
  </array>
  <key>WorkingDirectory</key><string>$ROOT</string>
  <key>StartCalendarInterval</key><dict><key>Hour</key><integer>13</integer><key>Minute</key><integer>0</integer></dict>
  <key>EnvironmentVariables</key><dict><key>PATH</key><string>/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin</string></dict>
  <key>StandardOutPath</key><string>$ROOT/logs/daily.log</string>
  <key>StandardErrorPath</key><string>$ROOT/logs/daily.log</string>
</dict></plist>
PL
  launchctl unload "$PLIST" 2>/dev/null || true
  launchctl load "$PLIST"
  echo "완료: 매일 오후 1시에 실행됩니다. (잠자기 중이던 시간은 깨어난 뒤 실행)"
else
  LINE="0 13 * * * cd $ROOT && .venv/bin/python -m blogauto run >> logs/daily.log 2>&1"
  ( crontab -l 2>/dev/null | grep -v 'blogauto run' ; echo "$LINE" ) | crontab -
  echo "완료: crontab 에 매일 13:00 실행이 등록됐습니다."
fi
