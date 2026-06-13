#!/bin/bash
sudo systemctl daemon-reexec && \
sudo systemctl daemon-reload && \
sudo systemctl enable dashboard && \
sudo systemctl start dashboard && \
chromium --kiosk http://localhost:8050 --noerrdialogs --disable-infobars --incognito
