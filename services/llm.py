"""
LLM 调用服务 - Gemini / OpenAI 兼容 API
"""
import time, traceback
from flask import request, jsonify
import requests as req

from logger import log_error, log_task_complete, log_task_error


def call_llm(project_state, persist_fn):
    """
    通用 LLM 调用接口
    body: { api_url, api_key, model, system_prompt, user_prompt, node_id }
    自动检测 Gemini 原生 API 与 OpenAI 兼容 API
    """
    data = request.json
    node_id = data.get('node_id')
    api_url = data.get('api_url', '').rstrip('/')
    api_key = data.get('api_key', '')
    model   = data.get('model', 'gpt-4o')
    system_prompt = data.get('system_prompt', '')
    user_prompt   = data.get('user_prompt', '')
    temperature   = data.get('temperature', 0.7)

    if node_id and node_id in project_state['nodes']:
        project_state['nodes'][node_id]['status'] = 'running'
        persist_fn()

    try:
        start_time = time.time()
        # 判断是否为 Gemini 原生 API
        is_gemini = 'generativelanguage.googleapis.com' in api_url

        if is_gemini:
            # Gemini 原生格式：用 ?key= 鉴权，contents 格式
            gemini_model = model
            url = f'https://generativelanguage.googleapis.com/v1beta/models/{gemini_model}:generateContent?key={api_key}'
            payload = {'contents': [{'role': 'user', 'parts': [{'text': user_prompt}]}]}
            if system_prompt:
                payload['system_instruction'] = {'parts': [{'text': system_prompt}]}
            payload['generationConfig'] = {'temperature': temperature}
            resp = req.post(url, json=payload, timeout=120)
        else:
            # OpenAI 兼容格式
            messages = []
            if system_prompt:
                messages.append({'role': 'system', 'content': system_prompt})
            messages.append({'role': 'user', 'content': user_prompt})
            headers = {'Authorization': f'Bearer {api_key}', 'Content-Type': 'application/json'}
            payload = {'model': model, 'messages': messages, 'temperature': temperature}
            resp = req.post(api_url + '/chat/completions', headers=headers, json=payload, timeout=120)

        if not resp.ok:
            raise RuntimeError(f'HTTP {resp.status_code}: {resp.text}')

        rj = resp.json()
        if is_gemini:
            result_text = rj['candidates'][0]['content']['parts'][0]['text']
        else:
            result_text = rj['choices'][0]['message']['content']

        duration = (time.time() - start_time) * 1000
        if node_id and node_id in project_state['nodes']:
            project_state['nodes'][node_id]['status'] = 'done'
            project_state['nodes'][node_id]['output'] = result_text
            persist_fn()

        log_task_complete('LLM', node_id, duration)
        return jsonify({'ok': True, 'text': result_text})

    except Exception as e:
        err = traceback.format_exc()
        log_error('LLM', e, f"model={model}, node_id={node_id}")
        if node_id and node_id in project_state['nodes']:
            project_state['nodes'][node_id]['status'] = 'error'
            project_state['nodes'][node_id]['error_log'] = err
            persist_fn()
        log_task_error('LLM', node_id, str(e))
        return jsonify({'ok': False, 'error': str(e), 'log': err}), 500
