# Private deployment

Local usage is preferred and needs no cloud account: `bash scripts/update.sh`.

Docker supports one private workspace per instance, not shared multi-user SaaS. Build the image, supply ATLAS_USERNAME and ATLAS_PASSWORD (at least 16 characters), and mount a writable persistent volume at /app/data (UID 10001). Bind published ports to loopback, for example 127.0.0.1:8000:8000. Use HTTPS through a separately configured proxy before exposing externally.

Mount prepared world.geojson at /app/frontend/world.geojson and geographic datasets under /app/data/maps. Google synchronization is disabled in authenticated deployments. Do not copy OAuth credentials or private data into images. Back up SQLite before changes.

Photo storage and serving are disabled. No hosting is provisioned. External providers may charge; verify their terms before using them.
