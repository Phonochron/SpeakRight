# Studio user guide

## Prepare your take

Select the microphone you will speak into. Open **Practice setup** to add a script or vocabulary hints. Both fields are optional. Separate hints with commas, such as `hedgehog, habitat`. The hints guide Whisper and can influence uncertain words. They do not guarantee a particular spelling.

After you save a script, select **Show cues** to display it in sections. Use **Previous** and **Next** to move between cues at your own pace. Studio keeps the script that was active when the take began for the later comparison.

## Record

Select **Start recording** and wait for **Listening**. The signal strip shows recent microphone activity. The live preview can revise earlier words as more speech comes in. Select **Stop** and wait for the completed text under **Take transcript**. **Ctrl+Enter** starts or stops a take when the main window is active.

**Detection** controls which audio reaches Whisper. **Silero VAD** is Studio’s default. **RMS compatibility** is the earlier energy-based gate. Use **Motion** to adjust the visual motion. **Off** keeps the stage still and leaves the microphone signal strip active.

## Review and export

Open **Review** after a take with recognized text.

- **Edit transcript** lets you correct the text. Select **Apply edits** to update the completed transcript in the main window.
- **Script comparison** aligns the original recognition with the saved script. It reports word matches and differences. Its results depend on what Whisper recognized and how closely you followed the script.
- **Restore original** puts the original recognition back in the editor.
- **Export text** saves the current editor content as a plain-text file, including any edits you have entered.

Export before starting a new take if you need the current transcript. Studio keeps audio in memory during the take and writes timing and event counts to `.studio-local/`. It writes transcript text to disk only when you export it.
