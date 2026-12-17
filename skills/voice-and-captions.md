# Skill: voice, word timings and captions (any language)

Use when the narration or dialogue audio is ready, or to plan timing before it exists.
Code: `hybrid/voice_kokoro.py`, `hybrid/kokoro_words.py`, `hybrid/captions.py` (the default path);
`engine/gcc/captions.py`, `engine/gcc/lipsync.py` (other voice sources and the speech scroll).

## The default path: Kokoro voice and gold word captions
1. Write `stories/<name>/lines.json`:
   ```json
   {"voice": "af_heart", "speed": 1.12, "lang": "en-us", "lead": 0.35, "tail": 0.6,
    "lines": [{"who": "narrator", "text": "First line.", "gap": 0.18},
              {"who": "nena", "text": "\"A quoted line.\"", "gap": 0.18}]}
   ```
   `who` is `narrator` or the character whose mouth moves; `gap` is the pause after the line in seconds.
   A line may carry emoji faces, written just before the word where the face changes
   (`"text": "😤 Stop that. 😵‍💫 I feel funny."`); add `"face": "nena"` to say whose face, if the
   narrator says the line. The voice step takes the emojis out, so Kokoro never reads them and they never
   reach `words.json` or the captions; `gcc.emoji.emoji_tracks` times them on the words
   (`skills/character-acting.md`, "Faces by emoji").
2. `python -m hybrid.voice_kokoro stories/<name>` writes `voice.wav`, `voice.json` (each line's start and end,
   with `who`) and `words.json` (each word's start and end). Word times come from Kokoro's own phoneme timings,
   so no aligner or download beyond the two model files is needed.
3. In `scene.py`, time each character's mouth from its own lines in `voice.json`.
4. After the picture and the mix: `python -m hybrid.captions out/<name>_silent.mp4 stories/<name>/words.json
   out/<name>_9x16.mp4 --audio out/<name>_mix.wav`. Options: `--words 3` (words per chunk), `--pos 0.72`
   (height), `--ass-only` (write the subtitle file and stop).

Caption look: Inter Black (in `fonts/inter`, no install needed), white with a dark brown outline, one to three
words a chunk that always fit one line, broken at punctuation and pauses; the spoken word turns gold (#FFD349)
and grows about 12%; each chunk pops in over 90 ms. Kokoro speaks English (and a few other languages) and has
no Tagalog voice, so a Tagalog story uses another voice with the same three files.

## Voice: any other source
The kit does not lock you to one voice or one service. Bring a wav or mp3 from:
- your own recording (best for Tagalog humour and natural Taglish),
- any text-to-speech tool that speaks your language (check it handles Tagalog before relying on it; an
  English-only voice will mispronounce it),
- several voices, one file per character line.

## Word timings (the alignment.json shape)
```json
{"words": [{"word": "Kuya,", "start": 0.12, "end": 0.48}, {"word": "nasaan", "start": 0.52, "end": 0.95}]}
```
Get them from the voice tool's timestamps if it gives any, from a forced aligner (for example WhisperX), or
as a rough estimate with `captions.spread_words(text, duration_s)` (time shared by letter count).

## From timings to the screen
```python
LINES = captions.lines_from_words('alignment.json', max_chars=42)   # breaks on punctuation, Tagalog included
LINES = captions.fit_to_scroll(LINES)                               # split anything too wide
captions.to_srt(LINES, 'out/captions.srt')                          # upload as subtitles too
mouth = captions.mouth_from_words('alignment.json')                 # mouth from the words, or:
mouth = lipsync.MouthTrack.from_audio('vo.wav', start_frame=0)      # mouth from the sound itself
```
Other ways in: `lines_from_clips(texts, wavs)` (one file per line), `lines_from_audio(texts, wav)` (one long
file, lines snapped to its pauses), `lines_from_rate(texts, wpm=150)` (no audio yet).

## Several speakers
`Dialogue({'lola': [track, ...], 'kuya': [track, ...]})`, then `TALK.at('lola', f)` inside `perform(..., speech=...)`.
Only the one speaking gets a moving mouth.

## Rules
- Picture fits the voice; never stretch the voice to fit the picture.
- Captions say what is spoken, in sentence case. Keep Tagalog spelling as written (ñ, ng, mga, apostrophes).
- Short-form: keep a caption line to about 5 to 8 words so it reads at a glance.
