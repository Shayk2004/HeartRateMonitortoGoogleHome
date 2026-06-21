from flask import Flask, request, jsonify
import logging
import os

app = Flask(__name__)

# Global variables to store trigger state and data
trigger_state = False
trigger_data = {}

# Ensure logs directory exists
if not os.path.exists("logs"):
    os.makedirs("logs")

# Configure logging
logging.basicConfig(
    filename="logs/heart_rate.log",
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)

@app.route("/", methods=["GET"])
def homepage():
    return jsonify({"message": "Home page for shays thing"}), 200

@app.route("/heart-rate", methods=["POST"])
def receive_heart_rate():
    global trigger_state, trigger_data
    try:
        data = request.json
        heart_rate = data.get("heartRate")
        status = data.get("status")  # "high" or "low"
        timestamp = data.get("timestamp")

        if not heart_rate or not status or not timestamp:
            logging.warning("Received invalid data: %s", data)
            return jsonify({"error": "Invalid data received"}), 400

        # Log the received heart rate data
        log_message = f"Received heart rate: {heart_rate} BPM, Status: {status}, Timestamp: {timestamp}"
        logging.info(log_message)
        print(log_message)  # Also print in console

        # Set the trigger state and store the data
        trigger_state = True
        trigger_data = data

        return jsonify({"message": "Heart rate data received"}), 200

    except Exception as e:
        logging.error("Error processing request: %s", str(e), exc_info=True)
        return jsonify({"error": "Internal Server Error"}), 500

@app.route("/trigger", methods=["GET"])
def get_trigger():
    """
    This endpoint returns the trigger state. If a trigger is active,
    it returns the trigger data and resets the state.
    """
    global trigger_state, trigger_data
    if trigger_state:
        response = {"trigger": True, "data": trigger_data}
        # Reset the trigger so it only fires once per POST
        trigger_state = False
        trigger_data = {}
    else:
        response = {"trigger": False}
    return jsonify(response), 200

if __name__ == "__main__":
    app.run(debug=True)