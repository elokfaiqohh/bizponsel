import os
os.environ['DATABASE_URL']='sqlite+pysqlite:///:memory:'
os.environ['SECRET_KEY']='test-secret-key-long-enough-1234567890'
os.environ['CORS_ALLOWED_ORIGINS']='https://bizponsel.pages.dev'
os.environ['STORAGE_PROVIDER']='mock'
from fastapi.testclient import TestClient
from app.main import create_app
app=create_app()
@app.get('/boom')
def boom(): raise RuntimeError('x')
@app.get('/httpboom')
def httpboom():
    from fastapi import HTTPException
    raise HTTPException(status_code=400, detail='bad')
c=TestClient(app, raise_server_exceptions=False)
r=c.get('/api/health', headers={'Origin':'https://evil.example.com'})
print('disallowed200', r.status_code, r.headers.get('access-control-allow-origin'))
r=c.get('/httpboom', headers={'Origin':'https://evil.example.com'})
print('disallowed400', r.status_code, r.headers.get('access-control-allow-origin'))
r=c.get('/boom', headers={'Origin':'https://evil.example.com'})
print('disallowed500', r.status_code, r.headers.get('access-control-allow-origin'))
r=c.post('/api/auth/register', headers={'Origin':'https://bizponsel.pages.dev'}, json={})
print('validation422', r.status_code, 'acao=', r.headers.get('access-control-allow-origin'))
r=c.get('/boom')
print('noorigin500', r.status_code, r.headers.get('access-control-allow-origin'))
