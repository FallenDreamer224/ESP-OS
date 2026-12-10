"""Strict decoding for the negotiated compact Remote PC USB tick."""
import re
from .protocol import ProtocolError

def decode_tick(value):
    def invalid():
        raise ProtocolError('E_FRAME', 'Malformed compact Remote PC state')
    if not isinstance(value, dict) or set(value) != {'f','p','s','c','r','t','q','x','v'}:
        invalid()
    limits = {'f':3, 'p':0xffffffff, 's':0xffffffff, 'c':63,
              't':900000, 'q':8, 'x':0xffffffff}
    if any(type(value[k]) is not int or not 0 <= value[k] <= limit for k,limit in limits.items()):
        invalid()
    if value['f'] == 2 or not isinstance(value['r'],str) or not re.fullmatch(r'[A-Za-z0-9_]{1,27}',value['r']):
        invalid()
    result = {'enabled':bool(value['f']&1), 'active':bool(value['f']&2),
              'pending':value['p'], 'session':value['s'], 'permissions':value['c'],
              'reason':value['r'], 'grant_remaining_ms':value['t'], 'queued':value['q'],
              'last_ack':value['x'], 'host_online':bool(value['f']&1),
              'controller_online':bool(value['f']&2), 'action':None}
    action = value['v']
    if action is not None:
        if not isinstance(action,list) or len(action)!=4 or not result['active']:
            invalid()
        ident,session,payload,age = action
        if (type(ident) is not int or not 1<=ident<=0xffffffff or type(session) is not int
            or session!=value['s'] or not session or type(age) is not int or not 0<=age<=1000
            or not isinstance(payload,str) or not payload.isascii() or len(payload)>103):
            invalid()
        result['action']={'id':ident,'session':session,'payload':payload,'age_ms':age}
    return result
