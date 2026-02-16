# Setting up Google credentials (step-by-step)

To let **notebooklm-to-vids** create Google Slides in your account, you need a **client secret** file from Google. You only do this once; after you sign in in the browser, a token is saved and reused.

## 1. Open Google Cloud Console

- Go to: **https://console.cloud.google.com**
- Sign in with the Google account you use for Drive and Slides.

## 2. Create or select a project

- At the top, click the project dropdown (it may say "Select a project" or show a project name).
- Click **New Project**, give it a name (e.g. "notebooklm-to-vids"), click **Create**.
- Or select an existing project.

## 3. Enable the required APIs

- In the left menu: **APIs & Services** > **Library** (or **Enabled APIs & services** > **+ ENABLE APIS AND SERVICES**).
- Search for **Google Drive API** -> open it -> click **Enable**.
- Search for **Google Slides API** -> open it -> click **Enable**.

## 4. Configure the OAuth consent screen (if asked)

- In the left menu: **APIs & Services** > **OAuth consent screen**.
- If you see "Configure consent screen":
  - Choose **External** (unless you use a Google Workspace org that requires Internal).
  - Click **Create**.
  - Fill **App name** (e.g. "notebooklm-to-vids") and **User support email** (your email). You can leave "Developer contact" as is.
  - Click **Save and Continue**.
  - Under **Scopes**: click **Add or Remove Scopes**, search for **Drive** and **Slides**, add ones that mention "See, edit, create, and delete" or "Full access" (or the default full-access scopes). Save.
  - Click **Save and Continue** through **Test users** (you can add your own email as a test user if the app is in "Testing") -> **Back to Dashboard**.

## 5. Create OAuth client credentials

- In the left menu: **APIs & Services** > **Credentials**.
- Click **+ Create Credentials** -> **OAuth client ID**.
- If prompted to set the consent screen, complete step 4 first.
- **Application type**: choose **Desktop app**.
- **Name**: e.g. "notebooklm-to-vids desktop".
- Click **Create**.
- A dialog appears with your **Client ID** and **Client secret**. Click **Download JSON** (or copy the JSON from the dialog).

## 6. Save the file in your project folder

- Rename the downloaded file to **`client_secret.json`** (if it has a long name like `client_secret_12345...json`, that is fine too).
- Put it **inside your notebooklm-to-vids project folder** (same folder where `run_gui.py` and `nlm2gvds/` live).

Example:

```
notebooklm-to-vids/
  client_secret.json   <-- here
  run_gui.py
  nlm2gvds/
  ...
```

If you put it somewhere else, set the environment variable **`NLM2GVDS_CLIENT_SECRET`** to the full path of that file.

## 7. Run the pipeline and sign in

- Run the app (GUI or CLI) **without** "Skip Google Slides export" / `--no-google`.
- The first time it needs to use Google, a **browser window** opens and asks you to sign in to your Google account and to **allow** the app to access Drive and Slides.
- After you allow, the app saves a token (e.g. in `~/.nlm2gvds_token.json`). The next runs will not ask you to sign in again unless the token expires.

---

## Troubleshooting

- **"client_secret not found"**: Make sure `client_secret.json` is in the project folder (or set `NLM2GVDS_CLIENT_SECRET` to its path).
- **"Access blocked" or "App not verified"**: For personal use, you can still click **Advanced** > **Go to notebooklm-to-vids (unsafe)** (or similar) to continue. For production use you would submit the app for verification.
- **"Redirect URI" error**: Ensure you created a **Desktop app** OAuth client, not a Web application.

## Alternative: service account

For scripts or servers (no browser), you can use a **service account**: create one under **Credentials** > **Create credentials** > **Service account**, download its JSON key, and set **`GOOGLE_APPLICATION_CREDENTIALS`** to that file path. The service account will need access to the Drive folder (or shared files) where you want the Slides created.
