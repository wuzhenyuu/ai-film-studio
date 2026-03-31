"""
文件上传/下载 API
"""
import os, uuid
from flask import Blueprint, jsonify, request, send_from_directory

from logger import log_file_upload

bp = Blueprint('file', __name__)

UPLOAD_DIR = os.path.join('cache', 'uploads')


@bp.route('/api/upload', methods=['POST'])
def upload_file():
    f = request.files.get('file')
    if not f:
        return jsonify({'error': 'no file'}), 400
    ext = os.path.splitext(f.filename)[1].lower()
    name = f"{uuid.uuid4().hex}{ext}"
    path = os.path.join(UPLOAD_DIR, name)
    f.save(path)
    file_size = os.path.getsize(path)
    log_file_upload(name, file_size)
    return jsonify({'filename': name, 'url': f'/api/file/{name}'})


@bp.route('/api/comfyui/upload', methods=['POST'])
def comfyui_upload_by_url():
    import requests
    data = request.json
    comfyui_url = data.get("comfyui_url", "http://127.0.0.1:8188")
    image_url = data.get("image_url")

    if not image_url:
        return jsonify({"error": "image_url is required"}), 400

    filename = image_url.split("/")[-1]
    file_path = os.path.join(UPLOAD_DIR, filename)

    if not os.path.exists(file_path):
        return jsonify({"error": f"file not found: {filename}"}), 404

    try:
        with open(file_path, "rb") as f:
            files = {"Image": (filename, f, "image/png")}
            payload = {"type": "input", "overwrite": "true"}
            res = requests.post(
                f"{comfyui_url}/upload/image",
                files=files,
                data=payload
            )

        if res.status_code != 200:
            return jsonify({"error": "ComfyUI upload failed", "detail": res.text}), 500

        return jsonify(res.json())

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@bp.route('/api/file/<filename>')
def get_file(filename):
    return send_from_directory(UPLOAD_DIR, filename)


@bp.route('/api/read_doc', methods=['POST'])
def read_doc():
    """读取上传的 docx/txt 文件内容"""
    filename = request.json.get('filename')
    path = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(path):
        return jsonify({'error': 'file not found'}), 404
    ext = os.path.splitext(filename)[1].lower()
    if ext == '.txt':
        with open(path, 'r', encoding='utf-8') as f:
            text = f.read()
    elif ext == '.docx':
        from docx import Document
        doc = Document(path)
        text = '\n'.join(p.text for p in doc.paragraphs)
    else:
        return jsonify({'error': 'unsupported format'}), 400
    return jsonify({'text': text})
