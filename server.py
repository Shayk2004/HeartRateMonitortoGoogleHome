import pychromecast
import time
import os
import http.server
import socketserver
import threading
import socket
import requests  # Make sure you have the requests library installed

from pychromecast.controllers.media import MediaController

# Function to get your local IP address
def get_local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        # Doesn't need to be reachable
        s.connect(('10.255.255.255', 1))
        IP = s.getsockname()[0]
    except Exception:
        IP = '127.0.0.1'
    finally:
        s.close()
    return IP

# Start a simple HTTP server to serve the MP3 file
def start_http_server(port=8000):
    # Change to the directory containing the MP3 file
    os.chdir(os.path.dirname(os.path.abspath(__file__)))  
    Handler = http.server.SimpleHTTPRequestHandler
    httpd = socketserver.TCPServer(("", port), Handler)
    print(f"Serving files at http://{get_local_ip()}:{port}")
    server_thread = threading.Thread(target=httpd.serve_forever)
    server_thread.daemon = True  # So the thread will exit when the main program exits
    server_thread.start()
    return httpd

def find_and_connect_to_google_home(device_name="Kitchen_display"):
    """
    Find and connect to a Google Home device by name.
    Returns the connected device if successful.
    """
    print("Discovering Google Home devices on your network...")
    chromecasts, browser = pychromecast.get_chromecasts(timeout=10)
    
    if not chromecasts:
        print("No Google Home devices found.")
        return None
    
    print("Discovered devices:")
    for cast in chromecasts:
        print(f"- {cast.cast_info.friendly_name}")
    
    target_device = None
    for cast in chromecasts:
        if cast.cast_info.friendly_name.lower() == device_name.lower():
            print(f"Found the device: {cast.cast_info.friendly_name}")
            target_device = cast
            break
    
    if not target_device:
        print(f"Couldn't find device: {device_name}")
        browser.stop_discovery()
        return None
    
    print(f"Connecting to {target_device.cast_info.friendly_name}...")
    target_device.wait()
    browser.stop_discovery()
    return target_device

def play_audio(cast, mp3_filename="audio.mp3", port=8000):
    """
    Play an MP3 file on the Google Home device.
    Modified to wait for the audio to finish playing (using a fixed duration or media duration if available).
    """
    if not cast:
        print("Device not connected.")
        return
    
    try:
        local_ip = get_local_ip()
        mp3_url = f"http://{local_ip}:{port}/{mp3_filename}"
        print(f"Playing {mp3_url} on {cast.cast_info.friendly_name}...")
        mc = cast.media_controller
        mc.play_media(mp3_url, 'audio/mp3')
        mc.block_until_active()
        
        # Try to determine the duration of the media; fallback to 5 seconds if unknown.
        duration = mc.status.duration
        if duration is None or duration <= 0:
            duration = 5
        
        # Wait for the duration (plus a small buffer)
        time.sleep(duration + 1)
        print("Audio playback finished.")
        
    except Exception as e:
        print(f"Error playing media: {e}")

def poll_ec2_trigger(ec2_url, cast, port, poll_interval=2):
    """
    Poll the EC2 instance's /trigger endpoint. If a trigger is received,
    play the audio.
    """
    while True:
        try:
            response = requests.get(f"{ec2_url}/trigger", timeout=5)
            print(response)
            if response.status_code == 200:
                data = response.json()
                if data.get("trigger"):
                    if data.get("data")["status"] == "high":
                        print("Trigger received from EC2, playing audio...")
                        play_audio(cast, "highBPM.mp3", port)
                    elif data.get("data")["status"] == "low":
                        print("Trigger received from EC2, playing audio...")
                        play_audio(cast, "lowBPM.mp3", port)
            time.sleep(poll_interval)
        except Exception as e:
            print(f"Error polling EC2 trigger: {e}")
            time.sleep(poll_interval)

def main():
    try:
        # Start HTTP server for serving the MP3 file
        port = 8000
        httpd = start_http_server(port)
        
        # Connect to your Google Home device (change device name if necessary)
        cast = find_and_connect_to_google_home("Kitchen display")
        if not cast:
            httpd.shutdown()
            return
        
        # URL of your EC2 instance (adjust this to your public endpoint and port)
        EC2_URL = "http://ec2-18-217-145-88.us-east-2.compute.amazonaws.com"
        
        # Start a background thread to poll the EC2 /trigger endpoint
        polling_thread = threading.Thread(target=poll_ec2_trigger, args=(EC2_URL, cast, port, 10))
        polling_thread.daemon = True
        polling_thread.start()
        
        print("Started polling EC2 trigger endpoint. Press Ctrl+C to stop.")
        # Keep the main thread alive
        while True:
            time.sleep(1)
            
    except KeyboardInterrupt:
        print("\nProgram interrupted by user.")
    except Exception as e:
        print(f"An error occurred: {e}")
    finally:
        try:
            cast.disconnect()
        except Exception:
            pass
        httpd.shutdown()

if __name__ == "__main__":
    main()
