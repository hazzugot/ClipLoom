# Share Cliploom safely

The downloadable ZIP contains only the source, starter scripts, two fonts with notices, screenshots and the setup guides. Share the original clean archive. Keep your edited copy and data folder private. For a private handoff, send the ZIP and its separate SHA-256 checksum to the intended recipient through a channel you trust.

## Put the source on GitHub

1. Review the files and confirm that you have rights to distribute the code and materials. No open-source licence has been selected for the original application code. Decide what permissions to grant before public release. Keep the bundled font notices.
2. Create an empty repository in your own GitHub account. Start private if you are still reviewing it. Leave automatic README, licence and gitignore creation off.
3. Extract a fresh copy of the release. Open a terminal **inside the folder containing README.md**. Keep the parent folder and CliploomData outside the repository.
4. Use [GitHub's existing-project instructions](https://docs.github.com/en/migrations/importing-source-code/using-the-command-line-to-import-source-code/adding-locally-hosted-code-to-github) or run the following from the fresh copy.

```sh
git init -b main
git add .gitattributes .gitignore README.md *.cmd *.sh bootstrap.py requirements.txt voice-requirements.txt assets docs examples studio tests web
git diff --cached --stat
git status --short
```

Check the staged list. Stop if it contains personal recordings, generated outputs, account identifiers, keys, client JSON, local settings or virtual environments. Inspect the example scripts and brand for accidental changes. After review, replace OWNER and REPOSITORY in the URL.

```sh
git commit -m "Initial Cliploom gameplay editor"
git remote add origin https://github.com/OWNER/REPOSITORY.git
git push -u origin main
```

A colleague with access can use **Code → Download ZIP**. For a versioned download, create a release tagged v1.1.0 and attach the original ZIP and checksum as a matched pair. The checksum applies to the exact attached file. GitHub's generated source archives may have different bytes.

## Included material and optional downloads

- DM Sans and Space Grotesk ship with their [DM Sans licence](../assets/fonts/dmsans-OFL.txt) and [Space Grotesk licence](../assets/fonts/spacegrotesk-OFL.txt).
- Python packages and the FFmpeg executable supplied via imageio-ffmpeg install separately. Review [imageio-ffmpeg](https://github.com/imageio/imageio-ffmpeg) and [FFmpeg](https://ffmpeg.org/legal.html) before redistributing any binaries.
- The optional [Kokoro model](https://huggingface.co/hexgrad/Kokoro-82M), [voice information](https://huggingface.co/hexgrad/Kokoro-82M/blob/main/VOICES.md) and [ONNX release](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) have their own terms. Review them for your intended use, especially commercial use. Voice setup derives a local copy with an additional output for timing. No voice files are included in this archive.
- Use your own authorised recordings. No game client, logo, character, soundtrack or account data is bundled. The game name in the example scripts describes the intended recording.

The optional automatic Python installation downloads a verified [uv wheel](https://pypi.org/project/uv/0.14.0/) and a managed Python runtime. These downloads are separate from the application archive.
