import urllib.request
import urllib.error
import json
from datetime import date, timedelta

BASE = 'http://127.0.0.1:5000/api'


def req(method, path, body=None):
    url = BASE + path
    data = None
    headers = {'Content-Type': 'application/json'}
    if body is not None:
        data = json.dumps(body).encode('utf-8')
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=10) as r:
            raw = r.read().decode('utf-8')
            return json.loads(raw)
    except urllib.error.HTTPError as e:
        try:
            msg = e.read().decode()
            return {'status':'error','http':e.code,'body':msg}
        except Exception:
            return {'status':'error','http':e.code}
    except Exception as e:
        return {'status':'error','error': str(e)}


if __name__ == '__main__':
    out = {}
    # 1. find a vacant room
    rooms = req('GET', '/rooms')
    out['rooms_count'] = len(rooms.get('data') if isinstance(rooms, dict) and rooms.get('status')=='ok' else [])
    room = None
    if isinstance(rooms, dict) and rooms.get('status')=='ok':
        for r in rooms['data']:
            if (r.get('status') or '').lower() == 'vacant':
                room = r
                break
    if not room:
        print(json.dumps({'error':'no vacant room found','rooms':rooms}, indent=2))
        raise SystemExit(1)

    out['chosen_room'] = room

    # 2. create guest
    guest = {'name':'E2E Test Guest','email':'e2e@example.com','phone':'0000000000'}
    g = req('POST','/guests', guest)
    out['create_guest'] = g
    guest_id = None
    try:
        guest_id = g['data']['id']
    except Exception:
        print(json.dumps({'error':'create guest failed','resp':g}, indent=2))
        raise SystemExit(1)

    # 3. create reservation
    today = date.today().isoformat()
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    res_body = {'guest_id': guest_id, 'room_id': room['id'], 'check_in_date': today, 'check_out_date': tomorrow}
    r = req('POST','/reservations', res_body)
    out['create_reservation'] = r
    res_id = None
    try:
        res_id = r['data']['id']
    except Exception:
        print(json.dumps({'error':'create reservation failed','resp':r}, indent=2))
        raise SystemExit(1)

    # 4. check in
    chk = req('PATCH', f'/reservations/{res_id}/checkin')
    out['checkin'] = chk

    # 5. add room-service order
    rs = req('POST','/room-service', {'reservation_id': res_id, 'item':'Water', 'amount':50})
    out['room_service'] = rs

    # 6. check out
    cout = req('PATCH', f'/reservations/{res_id}/checkout')
    out['checkout'] = cout

    # 7. housekeeping
    hk = req('POST','/housekeeping', {'room_id': room['id'], 'task_type':'Turn Down', 'description':'E2E test'})
    out['housekeeping'] = hk

    # 8. maintenance
    m = req('POST','/maintenance', {'room_id': room['id'], 'issue':'E2E test issue'})
    out['maintenance'] = m

    # 9. final rooms and reservations lists
    out['rooms_after'] = req('GET','/rooms')
    out['reservations_after'] = req('GET','/reservations')

    print(json.dumps(out, indent=2))
# Edited on 2026-04-09: minor non-functional change.
