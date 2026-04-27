#!/usr/bin/env python3
"""
Text to Speech with pyttsx3
Read text aloud, save to MP3/WAV, control rate/volume/voice.
Usage: python tts.py "Hello world"
       python tts.py --file input.txt --save output.mp3
       python tts.py --interactive
"""

import pyttsx3
import argparse
import sys
import os
import time

# === CONFIG ===
DEFAULT_RATE = 180 # Words per minute. 200 is default, 100 is slow, 300 is fast
DEFAULT_VOLUME = 1.0 # 0.0 to 1.0
DEFAULT_VOICE_ID = None # None = system default
SAVE_FOLDER = "tts_output"
# === END CONFIG ===

class TTS:
    def __init__(self):
        try:
            self.engine = pyttsx3.init()
        except Exception as e:
            print(f"Error initializing TTS engine: {e}")
            print("On Linux: sudo apt install espeak-ng")
            print("On Mac: brew install espeak")
            sys.exit(1)

        self.rate = DEFAULT_RATE
        self.volume = DEFAULT_VOLUME
        self.voices = self.engine.getProperty('voices')
        self.current_voice_id = DEFAULT_VOICE_ID
        self.setup_engine()

    def setup_engine(self):
        """Apply rate, volume, voice settings"""
        self.engine.setProperty('rate', self.rate)
        self.engine.setProperty('volume', self.volume)
        if self.current_voice_id:
            self.engine.setProperty('voice', self.current_voice_id)

    def list_voices(self):
        """Print all available voices"""
        print(f"\nAvailable Voices - {len(self.voices)} found:")
        print("-" * 80)
        for i, voice in enumerate(self.voices):
            name = voice.name
            lang = getattr(voice, 'languages', ['Unknown'])[0]
            gender = getattr(voice, 'gender', 'Unknown')
            vid = voice.id
            current = " ← CURRENT" if vid == self.engine.getProperty('voice') else ""
            print(f"{i:2}. {name:<30} Lang: {str(lang):<10} Gender: {str(gender):<10}{current}")
            print(f" ID: {vid}")
        print("-" * 80)

    def set_voice(self, voice_idx_or_id):
        """Set voice by index or ID"""
        if isinstance(voice_idx_or_id, int):
            if 0 <= voice_idx_or_id < len(self.voices):
                self.current_voice_id = self.voices[voice_idx_or_id].id
                self.setup_engine()
                return True
        else: # assume ID string
            for v in self.voices:
                if v.id == voice_idx_or_id:
                    self.current_voice_id = v.id
                    self.setup_engine()
                    return True
        return False

    def set_rate(self, rate):
        """Set speech rate 50-400 WPM"""
        self.rate = max(50, min(400, int(rate)))
        self.setup_engine()

    def set_volume(self, volume):
        """Set volume 0.0-1.0"""
        self.volume = max(0.0, min(1.0, float(volume)))
        self.setup_engine()

    def speak(self, text):
        """Speak text aloud"""
        if not text.strip():
            print("No text to speak")
            return
        print(f"Speaking: {text[:60]}{'...' if len(text) > 60 else ''}")
        self.engine.say(text)
        self.engine.runAndWait()

    def save_to_file(self, text, filepath):
        """Save speech to WAV or MP3 file"""
        if not text.strip():
            print("No text to save")
            return False

        # Ensure folder exists
        folder = os.path.dirname(filepath)
        if folder and not os.path.exists(folder):
            os.makedirs(folder)

        # pyttsx3 saves as WAV by default. MP3 needs ffmpeg on some systems
        if not filepath.lower().endswith(('.wav', '.mp3')):
            filepath += '.wav'

        print(f"Saving to {filepath}...")
        try:
            self.engine.save_to_file(text, filepath)
            self.engine.runAndWait()
            if os.path.exists(filepath):
                size_kb = os.path.getsize(filepath) / 1024
                print(f"Saved: {filepath} ({size_kb:.1f} KB)")
                return True
            else:
                print("Error: File not created")
                return False
        except Exception as e:
            print(f"Error saving file: {e}")
            return False

    def stop(self):
        """Stop speaking immediately"""
        self.engine.stop()

def read_file(filepath):
    """Read text from file"""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        print(f"Error: File not found: {filepath}")
        return None
    except Exception as e:
        print(f"Error reading file: {e}")
        return None

def interactive_mode(tts):
    """CLI loop for TTS"""
    print("=" * 60)
    print(" TEXT TO SPEECH - Interactive Mode")
    print("=" * 60)
    print("Commands: speak, save, voice, rate, volume, list, quit")
    print("-" * 60)

    while True:
        try:
            cmd = input("\n> ").strip().lower()
            if not cmd:
                continue

            if cmd in ['q', 'quit', 'exit']:
                break

            elif cmd == 'list':
                tts.list_voices()

            elif cmd.startswith('voice'):
                parts = cmd.split()
                if len(parts) == 2:
                    idx = parts[1]
                    if idx.isdigit():
                        if tts.set_voice(int(idx)):
                            print(f"Voice set to: {tts.voices[int(idx)].name}")
                        else:
                            print("Invalid voice index")
                    else:
                        if tts.set_voice(idx):
                            print(f"Voice set")
                        else:
                            print("Voice ID not found")
                else:
                    print("Usage: voice <index> or voice <id>")

            elif cmd.startswith('rate'):
                parts = cmd.split()
                if len(parts) == 2 and parts[1].isdigit():
                    tts.set_rate(int(parts[1]))
                    print(f"Rate set to {tts.rate} WPM")
                else:
                    print(f"Current rate: {tts.rate} WPM. Usage: rate 180")

            elif cmd.startswith('volume'):
                parts = cmd.split()
                if len(parts) == 2:
                    try:
                        vol = float(parts[1])
                        tts.set_volume(vol)
                        print(f"Volume set to {tts.volume}")
                    except:
                        print("Invalid volume")
                else:
                    print(f"Current volume: {tts.volume}. Usage: volume 0.8")

            elif cmd.startswith('speak'):
                text = cmd[5:].strip()
                if not text:
                    text = input("Enter text to speak: ")
                tts.speak(text)

            elif cmd.startswith('save'):
                parts = cmd.split(maxsplit=2)
                if len(parts) < 3:
                    print("Usage: save <filepath> <text>")
                    continue
                filepath = parts[1]
                text = parts[2]
                tts.save_to_file(text, filepath)

            elif cmd == 'help':
                print("Commands:")
                print(" speak <text> - Speak text aloud")
                print(" save <file> <text> - Save to WAV/MP3")
                print(" voice <index> - Change voice, see 'list'")
                print(" rate <wpm> - Set speed, 50-400")
                print(" volume <0.0-1.0> - Set volume")
                print(" list - Show voices")
                print(" quit - Exit")

            else:
                # Assume it's text to speak
                tts.speak(cmd)

        except KeyboardInterrupt:
            print("\nExiting...")
            break
        except Exception as e:
            print(f"Error: {e}")

def main():
    parser = argparse.ArgumentParser(
        description="Text to Speech with pyttsx3",
        epilog="Example: python tts.py 'Hello world' --save hello.wav"
    )
    parser.add_argument("text", nargs="*", help="Text to speak")
    parser.add_argument("-f", "--file", help="Read text from file")
    parser.add_argument("-s", "--save", help="Save to WAV/MP3 file instead of speaking")
    parser.add_argument("-v", "--voice", type=int, help="Voice index, see --list-voices")
    parser.add_argument("-r", "--rate", type=int, help="Speech rate 50-400 WPM")
    parser.add_argument("--volume", type=float, help="Volume 0.0-1.0")
    parser.add_argument("--list-voices", action="store_true", help="List voices and exit")
    parser.add_argument("-i", "--interactive", action="store_true", help="Interactive mode")
    args = parser.parse_args()

    tts = TTS()

    if args.list_voices:
        tts.list_voices()
        return

    if args.voice is not None:
        if not tts.set_voice(args.voice):
            print(f"Invalid voice index: {args.voice}")
            return

    if args.rate:
        tts.set_rate(args.rate)

    if args.volume is not None:
        tts.set_volume(args.volume)

    # Get text from args or file
    text = None
    if args.file:
        text = read_file(args.file)
        if text is None:
            return
    elif args.text:
        text = " ".join(args.text)

    if args.save:
        if not text:
            print("Error: No text to save. Use 'text' or --file")
            return
        tts.save_to_file(text, args.save)
    elif text:
        tts.speak(text)
    elif args.interactive:
        interactive_mode(tts)
    else:
        # No text provided, enter interactive
        interactive_mode(tts)

if __name__ == "__main__":
    main()