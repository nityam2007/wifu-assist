import tkinter as tk
from tkinter import PhotoImage
import threading
import time
import random
from pathlib import Path
from utils import ART_DIR, IMAGES, TALK_SEQUENCE, check_art_exists
from brain import Brain
from audio import AudioEngine

class AnimeAssistantApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Wifu Assist")
        self.root.geometry("400x600")
        
        # Check Art
        if not check_art_exists():
            print("Missing ART files. Exiting.")
            self.root.destroy()
            return

        # Setup Canvas/Label for Image
        self.label = tk.Label(root, bg="white")
        self.label.pack(expand=True, fill="both")

        # Load Images
        self.images = {}
        for key, filename in IMAGES.items():
            path = ART_DIR / filename
            if path.exists():
                self.images[key] = PhotoImage(file=str(path))
            else:
                # Placeholder if missing (though check_art_exists handles this)
                self.images[key] = None

        self.current_state = "idle"
        self.update_image("idle")

        # Init Subsystems
        self.brain = Brain()
        self.brain.check_model()
        self.audio = AudioEngine()

        # Start Listen Loop
        self.listening = True
        self.listen_thread = threading.Thread(target=self.listen_loop, daemon=True)
        self.listen_thread.start()

        # Animation Loop
        self.animate_talking()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def update_image(self, state):
        if state in self.images and self.images[state]:
            self.label.config(image=self.images[state])
            self.current_state = state

    def animate_talking(self):
        """Updates image during talking state."""
        if self.audio.is_speaking:
            # Randomly pick from talk sequence or just cycle
            frame = random.choice(TALK_SEQUENCE)
            # Occasional emotion
            if random.random() < 0.1:
                frame = "happy"
            elif random.random() < 0.05:
                frame = "surprised"
            
            self.update_image(frame)
            # Schedule next frame in 150ms
            self.root.after(150, self.animate_talking)
        else:
            # If not speaking, return to idle if we were talking
            if self.current_state in ["talk_1", "talk_2", "talk_3", "happy", "surprised"]:
                 self.update_image("idle")
            # Re-check in 200ms
            self.root.after(200, self.animate_talking)

    def listen_loop(self):
        while self.listening:
            try:
                # Wait if processing or speaking (don't listen during TTS!)
                while self.audio.is_processing or self.audio.is_speaking:
                    time.sleep(0.1)
                
                # Wait for TTS queue to be empty
                self.audio.tts_queue.join()
                
                # Longer delay after speaking ends to avoid mic picking up speaker
                time.sleep(1.0)

                # Blocking listen
                user_text = self.audio.listen()
                
                if user_text:
                    # Switch to thinking
                    self.root.after(0, lambda: self.update_image("thinking"))
                    
                    # Generate Response
                    response = self.brain.generate_response(user_text)
                    print(f"Response: {response}")
                    
                    # Speak (this queues, but we wait above before listening again)
                    self.audio.speak(response)
                    
                    # Image update handled by animate_talking checking is_speaking
            except Exception as e:
                print(f"Listen Loop Error: {e}")
                import traceback
                traceback.print_exc()
                time.sleep(1)

    def on_close(self):
        self.listening = False
        self.root.destroy()
