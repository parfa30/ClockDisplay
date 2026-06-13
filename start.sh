#!/bin/bash
sudo systemctl daemon-reexec && \
sudo systemctl daemon-reload && \
sudo systemctl enable dashboard && \
sudo systemctl start dashboard

echo "Waiting for dashboard to start..."
until curl -s http://localhost:8050 > /dev/null; do
    sleep 1
done

chromium --kiosk http://localhost:8050 --noerrdialogs --disable-infobars --incognito --disable-logging --log-level=3
