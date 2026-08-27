import threading
import asyncio
from ding_server import main as ding_main
from mcp_client import main as mcp_main
import time
from pathlib import Path
from watchdog.observers import Observer
import yaml
from watchdog.events import FileSystemEventHandler


class MyHandler(FileSystemEventHandler):
    def __init__(self, restart_event:asyncio.Event) -> None:
        super().__init__()
        self.revent = restart_event

    def on_modified(self, event):
        if not event.is_directory:
            print(f"📝 文件已修改: {event.src_path}")
            self.revent.set()

    def on_created(self, event):
        print(f"✨ 新文件创建: {event.src_path}")
        self.revent.set()

    def on_deleted(self, event):
        print(f"🗑️ 文件已删除: {event.src_path}")
        self.revent.set()

    def on_moved(self, event):
        print(f"🚚 文件移动: 从 {event.src_path} 到 {event.dest_path}")
        self.revent.set()


def watch_mcp(revent):
    config_path = Path(__file__).resolve().parent / "config.yml"
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    path = Path(__file__).resolve().parent.as_posix().replace('\\', '/') + config.get('mcps')
    event_handler = MyHandler(revent)
    observer = Observer()
    observer.schedule(event_handler, path, recursive=True)
    
    print(f"🚀 正在监控文件夹: {path}...")
    observer.start()
    try:
        while True:
            time.sleep(1)
    except (KeyboardInterrupt, SystemExit):
        observer.stop()
    finally:
        observer.stop()
        observer.join()


def main():
    thread_ding = threading.Thread(target=ding_main, kwargs={'test': False}, daemon=True)
    restart_event = asyncio.Event()
    thread_mcp = threading.Thread(target=lambda: asyncio.run(mcp_main(use_robot=True, revent=restart_event)), daemon=True)
    watch_thread = threading.Thread(target=watch_mcp, args=(restart_event,), daemon=True)

    watch_thread.start()
    thread_ding.start()
    thread_mcp.start()

    
    try:
        while True:
            if not thread_ding.is_alive() or not thread_mcp.is_alive():
                print("ding服务或者mcp服务已停止，正在退出...")
                break
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n正在停止服务...")


if __name__ == "__main__":
    main()
