# Gita in Telugu: design

**Why:** a calm daily habit for one family. Press play, hear a sloka, hear it explained in Telugu.

**Goals:** big play button; Sanskrit recitation, then spoken Telugu explanation; Telugu script on screen; 1/3/5 slokas a day in order; resumes where you stopped, missing a day skips nothing; repeat, next, previous, slower speed; browse any sloka; offline download; works on iPhone and Android.
**Non-goals:** app stores, accounts, ads, sync between phones, in-app reminders (use the phone's alarm).
**Anti-goals:** guilt about missed days; small text; playback that stalls silently.

**Approaches:** (1) installable web app: one codebase, no fees, home screen icon. Chosen for family use. (2) Native app: better reminders, but Apple's yearly fee and store review. (3) Phone's built-in speech: no audio files, but the voice varies by phone and offline is unreliable.

**Content:** Sanskrit text and recitation from `gita/gita` (Unlicense; reciter not named there). Telugu explanations newly written, needing review by someone who knows the Gita. Speech is pre-generated, so every phone hears the same voice.

**Order:** chapter 1 for approval of voice and Telugu, then 2 to 18.

## Changes asked for while building
- Always 1 sloka a day (no 3 or 5).
- "Ask Krishna" screen: the user's cosmic Krishna picture, animated, with a deep echoing voice and an expression that suits the question. 28 stored answers plus one for distress work offline; other questions use Claude when the page is opened inside Claude.
- Questions may be typed in Telugu, English or Telugu in English letters; replies follow the same letters.
- Look: dark gold, taken from the user's two pictures.
- Second picture (smiling Krishna, credited to ai.raasverse) for gentle and joyful answers; the cosmic one for sorrow, fear and firmness.
- Doubts can be spoken: dictation, browser speech recognition, or the keyboard's mic with automatic sending.
- Quiet flute, silent while listening to the person, with an off button. Interface in Telugu or English. The family's name small at the top (`#owner` in index.html; left empty in this public copy).
- Krishna begins every reply with "హే పార్థా". Slow cosmic night sky behind every screen, with 11:11 at the top middle.
- No connection to Claude. Optional online answers from Gemini with the listener's own key; otherwise nothing is sent out. Krishna has 54 recorded answers, plus a recorded reply for anything else. The app keeps itself on the phone on first opening.
- Krishna calls the listener by name (364 recorded names); "హే పార్థా" when no name is given.
- Softer voices for the meaning and for Krishna. The word being said is lit, in Telugu and in English letters.
- The interface opens in English; Telugu by button.
