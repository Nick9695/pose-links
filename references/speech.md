# Prepare a take

Run the commands from the skill folder. Python 3.9+ uses only its standard library. The Windows package includes the offline [Rhubarb Lip Sync 1.14.0](https://github.com/DanielSWolf/rhubarb-lip-sync/releases/tag/v1.14.0) executable and required res directory. In the source package point `--rhubarb` at a trusted executable from the matching OS release, keep res beside it or set RHUBARB_PATH to the executable. PATH is also supported. No audio service is called. A missing dependency requires the user's normal permission for installation. A 16-bit mono or stereo PCM WAV works directly. MP3, M4A, OGG, FLAC and other supported formats use an existing local FFmpeg on PATH. Only the first audio stream is decoded. Use a dry single-speaker stem.

```sh
python scripts/speech_sync.py "dialogue.wav" take01
python scripts/speech_sync.py "line.mp3" take02 --transcript "line.txt" --style curious --acting 0.45
python scripts/speech_sync.py "voice.wav" take03 --language hi --profile visemes
python scripts/speech_sync.py "line.wav" take04 --cues "aligned.json" --acting 0
python scripts/speech_sync.py "line.wav" take05 --beats "beats.json" --fps 60 --seed 23
```

Use the actual interpreter name, such as python3 or py -3. Use a fresh folder for each take. The source WAV stays unchanged. Takes support 50 ms through one hour. Work a scene at a time for long recordings to limit memory, Blender key count and engine load times.

- English uses PocketSphinx. Optional UTF-8 dialogue text biases recognition. It does not impose exact word boundaries. Use a faithful transcript without stage directions. For any language other than en, the language-independent phonetic mode recognizes sounds without English word recognition. Review its output closely.
- For corrected alignment, copy a performance JSON, edit its mouthCues and pass that file with --cues. Alternatively supply Rhubarb JSON containing mouthCues with numeric start and end seconds and an A through H or X value. Timings must be ordered, non-overlapping and fit the WAV. This path bypasses the recognizer. Gaps become silence.
- Choose neutral, warm, curious, serious, concerned or bright with --style. The default is warm. Acting spans 0 to 1. Start around 0.25 for quiet conversation or 0.6 for a character performance. Zero omits expression channels. Blinks remain full closures when acting is enabled. A stable seed keeps eye timing repeatable.
- Optional beats are a JSON array, ordered by seconds. Each change eases in over about 0.32 s. Use a beat before a word where expression should lead. A beat at zero begins with a transition from the starting style.

```json
[{"time":1.1,"style":"curious","weight":0.65},{"time":3.4,"style":"bright","weight":0.8}]
```

Treat pitch, emphasis and transcript context as review evidence. The automatic generator uses acoustic energy, pauses and style choices. It does not transcribe, identify speakers, detect sarcasm, or solve tongue geometry. Test without a transcript before assuming one is needed.
