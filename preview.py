"""Start only an offline preview on a free loopback port."""
import os
import socket
import threading
import webbrowser
import uvicorn
os.environ["HSP_MODE"]="preview"

def main():
    with socket.socket() as sock:
        try:
            sock.bind(("127.0.0.1",8794))
        except OSError:
            sock.bind(("127.0.0.1",0))
        addr="http://127.0.0.1:%s/" % sock.getsockname()[1]
        print("双轮预览 · 仅模拟数据",addr," 按 Control + C 停止。",flush=True)
        server=uvicorn.Server(uvicorn.Config("main:app",access_log=False))
        def launch():
            while not server.started:
                if server.should_exit:
                    return
                threading.Event().wait(0.1)
            webbrowser.open(addr)
        if os.getenv('HSP_NO_BROWSER')!='yes':
            threading.Thread(target=launch,daemon=True).start()
        server.run(sockets=[sock])

if __name__=="__main__":
    main()
