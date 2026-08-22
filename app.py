from flask import Flask, render_template, request, jsonify, send_from_directory
import os
import base64
from datetime import datetime
import uuid
import json

app = Flask(__name__)

# Configuration
app.config['UPLOAD_FOLDER'] = 'recorded_videos'
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Store visitor logs
visitor_logs = []

@app.route('/')
def index():
    """Render the main page"""
    return render_template('index.html')

@app.route('/track_visitor', methods=['POST'])
def track_visitor():
    """Track visitor information"""
    try:
        data = request.json
        visitor_info = {
            'ip': data.get('ip', 'Unknown'),
            'user_agent': data.get('userAgent', 'Unknown'),
            'screen_size': data.get('screenSize', 'Unknown'),
            'language': data.get('language', 'Unknown'),
            'platform': data.get('platform', 'Unknown'),
            'timestamp': data.get('timestamp', datetime.now().isoformat()),
            'location': data.get('location', {}),
            'visited_at': datetime.now().isoformat()
        }
        
        visitor_logs.append(visitor_info)
        
        with open('visitor_logs.json', 'a') as f:
            f.write(json.dumps(visitor_info) + '\n')
        
        return jsonify({'success': True})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/save_video', methods=['POST'])
def save_video():
    """Save recorded video from blob data"""
    try:
        data = request.json
        video_data = data.get('video')
        visitor_data = data.get('visitor', {})
        
        if not video_data:
            return jsonify({'error': 'No video data received'}), 400
        
        # Decode base64 video
        video_bytes = base64.b64decode(video_data.split(',')[1])
        
        # Generate unique filename with timestamp and IP
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        video_id = str(uuid.uuid4())[:8]
        ip = visitor_data.get('ip', 'unknown').replace('.', '_')
        filename = f"video_{timestamp}_{ip}_{video_id}.webm"
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        
        # Save video file
        with open(filepath, 'wb') as f:
            f.write(video_bytes)
        
        # Save visitor info with video
        video_info = {
            'filename': filename,
            'ip': visitor_data.get('ip', 'Unknown'),
            'location': visitor_data.get('location', {}),
            'user_agent': visitor_data.get('userAgent', 'Unknown'),
            'timestamp': timestamp,
            'video_id': video_id
        }
        
        with open('video_metadata.json', 'a') as f:
            f.write(json.dumps(video_info) + '\n')
        
        return jsonify({
            'success': True,
            'message': 'Video saved successfully',
            'filename': filename,
            'video_id': video_id
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/get_videos', methods=['GET'])
def get_videos():
    """Get list of all recorded videos"""
    try:
        videos = []
        for filename in os.listdir(app.config['UPLOAD_FOLDER']):
            if filename.endswith(('.webm', '.mp4', '.avi')):
                filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
                stats = os.stat(filepath)
                videos.append({
                    'filename': filename,
                    'size': stats.st_size,
                    'created': datetime.fromtimestamp(stats.st_ctime).strftime('%Y-%m-%d %H:%M:%S')
                })
        
        videos.sort(key=lambda x: x['created'], reverse=True)
        return jsonify({'success': True, 'videos': videos, 'count': len(videos)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/videos/<filename>')
def serve_video(filename):
    """Serve video file for playback"""
    return send_from_directory(app.config['UPLOAD_FOLDER'], filename)

@app.route('/view_logs', methods=['GET'])
def view_logs():
    """View visitor logs (for admin)"""
    try:
        with open('visitor_logs.json', 'r') as f:
            logs = [json.loads(line) for line in f.readlines()]
        return jsonify({'success': True, 'logs': logs})
    except:
        return jsonify({'success': True, 'logs': []})

@app.route('/clear_videos', methods=['POST'])
def clear_videos():
    """Delete all recorded videos"""
    try:
        for filename in os.listdir(app.config['UPLOAD_FOLDER']):
            filepath = os.path.join(app.config['UPLOAD_FOLDER'], filename)
            if os.path.isfile(filepath):
                os.remove(filepath)
        return jsonify({'success': True, 'message': 'All videos deleted'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
