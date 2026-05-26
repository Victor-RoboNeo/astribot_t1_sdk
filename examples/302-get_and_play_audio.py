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
File: 302-get_and_play_audio.py
Brief: Example code for Astribot Robotics.
       Simplified audio recording, playback, and status display.
"""

import cv2
import os
import time
import numpy as np
from astribot_sdk import Astribot

# Global variables
image_message = "Press 'r' to record, 's' to stop, 'p' to play, 'q' to quit"
audio_data = None

def update_status_image(status):
    """Update the status image with the current message."""
    img = np.zeros((200, 550, 3), dtype=np.uint8)
    font = cv2.FONT_HERSHEY_SIMPLEX
    cv2.putText(img, status, (10, 100), font, 0.6, (255, 255, 255), 1, cv2.LINE_AA)
    return img

if __name__ == '__main__':
    astribot = Astribot()
    if astribot.activate_audio() == False:
        print(f"Failed to activate audio, please check audio driver deployment status and system monitor running status")
        os._exit(1)

    total_seconds = 10
    astribot.record_audios(stream=False)
    print(f"Recording for {total_seconds} seconds with non-stream mode ", end="", flush=True)
    
    for _ in range(total_seconds):
        time.sleep(1)
        print(".", end="", flush=True)
        
    print("\n Record end!")
    
    astribot.stop_record_audios()  # Get recorded audio data
    """
    if audio_data is None:
        audio_data = generate_tones(1.5,32000,900,200)
    if audio_data is not None:
        print("Playing audio...")
        audio_data = audio_data[:,:2]
    info = {
        "channels":2 #or: audio_info['channels']
    }
    astribot.pub_speaker_data(audio_data*db_to_linear(200),info) # audio_data shape must be (samples, channels)
    print(f"Sleep {total_seconds} seconds to wait speaker finish play...")
    time.sleep(total_seconds)

    microphone_stream_queue = astribot.record_audios(stream=True) # A queue stores chunks of audio recordings.
    print(f"Recording for {total_seconds} seconds with stream mode ", end="", flush=True)
    for _ in range(total_seconds):
        time.sleep(1)
        print(".", end="", flush=True)
        
    print("\n Record end!")

    audio_data, audio_info = astribot.stop_record_audios()  # Obtain the complete audio data.
    if audio_data is not None and audio_info is not None:
        print(audio_data.shape) # shape:(samples, channels)
        print(audio_info) # samplerate and channels

    print("Playing audio in slices...")
    while not microphone_stream_queue.empty():
        audio_data_piece = microphone_stream_queue.get()
        info = {
            "channels":2 # audio_info['channels']
        }
        astribot.pub_speaker_data(audio_data_piece[:,:2]*db_to_linear(200), info)
    print("Done.")
    """
    print(f"Sleep {total_seconds} seconds to wait speaker finish play...")
    time.sleep(total_seconds)
    astribot.deactivate_audio()
