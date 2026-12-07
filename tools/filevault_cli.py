"""Local FileVault operations; explicit flags are required for destructive changes."""
import argparse,getpass,ipaddress,json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from desktop.protocol import Client,SerialTransport,TcpTransport,ProtocolError
from desktop.filevault import FileVault,remote_path

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--port');p.add_argument('--tcp',help='Trusted private IPv4; token is prompted without echo')
    sub=p.add_subparsers(dest='action',required=True)
    for name in ['list','stat','mkdir','delete']:
        command=sub.add_parser(name);command.add_argument('path',nargs='?' if name=='list' else None,default='/' if name=='list' else None)
        if name=='delete':command.add_argument('--confirm',action='store_true')
    r=sub.add_parser('rename');r.add_argument('source');r.add_argument('destination')
    for name in ['upload','download']:
        command=sub.add_parser(name);command.add_argument('source');command.add_argument('destination');command.add_argument('--replace',action='store_true')
    b=sub.add_parser('backup');b.add_argument('destination')
    for name in ['preview-restore','restore']:
        command=sub.add_parser(name);command.add_argument('archive')
        if name=='restore':command.add_argument('--confirm-replace',action='store_true')
    args=p.parse_args();client=None
    try:
        if args.tcp:
            address=ipaddress.ip_address(args.tcp)
            if address.version!=4 or not address.is_private or address.is_loopback or address.is_multicast:raise ProtocolError('E_NETWORK','Trusted private IPv4 only')
            client=Client(TcpTransport((str(address),7341)))
            auth=client.request('AUTH '+getpass.getpass('TCP token (not logged): '))
            if not auth['ok']:raise ProtocolError(auth['code'])
        else:client=Client(SerialTransport(args.port))
        client.hello();r=client.request('START filevault')
        if r['code'] not in ['OK','E_STATE']:raise ProtocolError(r['code'])
        vault=FileVault(client)
        if args.action=='list':result=vault.listing(args.path)
        elif args.action=='stat':result=vault.stat(args.path)
        elif args.action=='mkdir':result=vault.call('FV_MKDIR '+remote_path(args.path))
        elif args.action=='delete':
            if not args.confirm:raise ProtocolError('E_CONFIRM','Use --confirm after reviewing the target')
            result=vault.call('FV_DELETE '+remote_path(args.path))
        elif args.action=='rename':result=vault.call('FV_RENAME '+remote_path(args.source)+' '+remote_path(args.destination))
        elif args.action=='upload':result=vault.upload(args.source,args.destination,args.replace)
        elif args.action=='download':result=vault.download(args.source,args.destination,args.replace)
        elif args.action=='backup':result=vault.backup(args.destination)
        elif args.action=='preview-restore':result=vault.restore_plan(args.archive)
        else:
            if not args.confirm_replace:raise ProtocolError('E_CONFIRM','Review preview-restore, then use --confirm-replace')
            result=vault.restore(args.archive,replace=True)
        print(json.dumps(result,indent=2));return 0
    except Exception as exc:print(str(exc),file=sys.stderr);return 1
    finally:
        if client:client.close()
if __name__=='__main__':sys.exit(main())
