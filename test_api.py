import urllib.request, json, sys

# 测试场景初始化
print('=== 初始化场景 ===')
try:
    req = urllib.request.Request(
        'http://127.0.0.1:5000/api/scene/init',
        data=json.dumps({'num_objects': 5}).encode(),
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    with urllib.request.urlopen(req, timeout=90) as res:
        d = json.loads(res.read())
    print('success:', d.get('success'))
    print('backend:', d.get('simulator', {}).get('backend'))
    print('scene:', d.get('simulator', {}).get('scene'))
    print('objects:', len(d.get('simulator', {}).get('visible_objects', [])))
except Exception as e:
    print('init error:', e)
    sys.exit(1)

# 测试 VAE 语义编码
print('\n=== 语义通信编码 ===')
try:
    req2 = urllib.request.Request(
        'http://127.0.0.1:5000/api/semantic/encode',
        data=json.dumps({'snr_db': 15, 'drop_rate': 0.3}).encode(),
        headers={'Content-Type': 'application/json'},
        method='POST'
    )
    with urllib.request.urlopen(req2, timeout=180) as res2:
        d2 = json.loads(res2.read())
    print('success:', d2.get('success'))
    print('compression_ratio:', d2.get('compression_ratio'))
    print('encode_time_ms:', d2.get('encode_time_ms'))
    print('vae_real:', d2.get('vae_real'))
    print('recon_b64_len:', len(d2.get('reconstructed_base64', '')))
except Exception as e:
    print('vae error:', e)
