#!/usr/bin/env python3
# -*- coding: utf-8 -*-
# -----------------------------------------------------------------------------
# Copyright (c) 2025, Astribot Co., Ltd.
# All rights reserved.
# License: BSD 3-Clause License
# -----------------------------------------------------------------------------
# Author: Astribot Team
# -----------------------------------------------------------------------------

"""
File: 304-get_and_play_audio.py
Brief: Record from the robot microphone and play it back via AstribotAudio.
"""

import time

from astribot_sdk import AstribotAudio


def main():
    # 1. Instantiate our audio operation class
    audio = AstribotAudio()

    for i in range(100):
        temp = input(f"Press Enter to record {i} time, and q to quit: ")
        if temp == "q":
            break

        # 2. Record for 5 seconds
        print("Record 5 seconds...")
        audio_chunk=audio.record_audio(duration=5)

        # 3. Wait briefly (Optional)
        time.sleep(1)

        # 4. Play back the recorded audio
        print("Playback...")
        audio.play_audio(audio_chunk)
        while audio.is_audio_playing:
            time.sleep(0.1)

    # 5. Clean up and deactivate hardware
    audio.deactivate_audio()
    audio.shutdown()


if __name__ == "__main__":
    main()
