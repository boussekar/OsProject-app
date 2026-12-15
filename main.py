"""
Interactive Operating System Concurrency Visualizer with an Integrated Assistant
================================================================================
Producer-Consumer problem (several producers, several consumers, bounded buffer)
synchronised with semaphores - animated, controllable, and explained by a chatbot.

Run:        python main.py
Requires:   Python 3.9+ with Tkinter (bundled with the Windows/macOS installers;
            on Debian/Ubuntu:  sudo apt install python3-tk).   No other package.

Optional:   set ANTHROPIC_API_KEY (and optionally ANTHROPIC_MODEL) to let the
            assistant use the Claude API; without it the assistant runs fully
            offline with its built-in knowledge base and language parser.

Files:      simulation.py  semaphore-based simulation engine (no GUI)
            chatbot.py     assistant: Q&A about OS concepts + natural-language control
            gui.py         Tkinter animation, controls, event log and chat panel
            test_core.py   unit tests  (python -m unittest)
"""
from gui import App


def main() -> None:
    App().run()


if __name__ == "__main__":
    main()
