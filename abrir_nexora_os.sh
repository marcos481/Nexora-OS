#!/usr/bin/env bash
cd ~/projeto_nexora_os
source venv/bin/activate
pgrep -f "uvicorn main:app.*8000" >/dev/null || nohup uvicorn main:app --host 127.0.0.1 --port 8000 >/tmp/nexora_os_api.log 2>&1 &
pgrep -f "streamlit run frontend.py.*8502" >/dev/null || nohup streamlit run frontend.py --server.port 8502 --server.headless true >/tmp/nexora_os_ui.log 2>&1 &
sleep 2
firefox http://localhost:8502 &
