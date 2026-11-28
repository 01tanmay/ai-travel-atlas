# Private deployment (release candidate)
Local usage is unchanged: bash scripts/update.sh. No cloud account is required.
For a separate private workspace, build the Docker image and use a different persistent
volume and credentials for each instance. This is instance isolation, not shared
multi-user SaaS. Put the instance behind HTTPS before exposing it externally.
Set ATLAS_USERNAME and a unique ATLAS_PASSWORD of at least 16 characters.
Bind the published port to loopback, e.g. 127.0.0.1:8000:8000.
Mount a writable data volume at /app/data (UID 10001). Copy the optional geographic
data into the volume and mount world.geojson at /app/frontend/world.geojson.
Google synchronization is deliberately disabled for authenticated deployment; use
the existing local personal instance for Google OAuth. Do not copy OAuth credentials
or personal data into a container image. Back up the volume before migrations.
No hosting is provisioned by this repository. Hosting providers may charge; verify
their terms before deploying. The image does not include a managed TLS proxy.

Photo uploads and image serving are disabled. Existing local image files are not deleted automatically. Album titles remain text evidence.
