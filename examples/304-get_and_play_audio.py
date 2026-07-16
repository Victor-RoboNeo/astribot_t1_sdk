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

import numpy as np

from astribot_sdk import AstribotAudio, logger

# Playback gain. The raw mic capture is quiet, so scale the samples up
# before sending them to the speaker. Tune this if it is still too soft
# (higher = louder) or starts clipping/distorting (lower). 1.0 = no change.
GAIN = 80.0


def amplify(pcm: np.ndarray, gain: float) -> np.ndarray:
    """Scale int16 PCM by ``gain`` with hard clipping to avoid overflow."""
    scaled = pcm.astype(np.float32) * gain
    return np.clip(scaled, -32768, 32767).astype(np.int16)


def main():
    # 1. Instantiate our audio operation class and bring up the hardware
    audio = AstribotAudio()
    audio.activate_audio()

    for i in range(100):
        temp = input(f"Press Enter to record {i} time, and q to quit: ")
        if temp == "q":
            break

        # 2. Record a fixed 5 seconds (blocking, returns a numpy int16 array)
        logger.info("Record 5 seconds...")
        audio_chunk = audio.get_microphone_duration(seconds=5)

        # 2.5 Amplify the captured audio so playback is loud enough
        audio_chunk = amplify(audio_chunk, GAIN)

        # 3. Wait briefly (Optional)
        time.sleep(1)

        # 4. Play back the recorded audio (blocks until playback finishes)
        logger.info(f"Playback (gain x{GAIN})...")
        audio.pub_speaker_duration(audio_chunk)

    # 5. Clean up and deactivate hardware
    audio.deactivate_audio()
    audio.shutdown()
    logger.info("Example 304 finished")


if __name__ == "__main__":
    main()
