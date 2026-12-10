"""Hard wall-clock limit for fresh crawls in an isolated child process."""
import multiprocessing as mp
from .crawler import crawl

def _child(conn,seed,max_pages):
    try:
        conn.send((True,crawl(seed,max_pages=max_pages)))
    except Exception as exc:
        conn.send((False,type(exc).__name__))
    finally:
        conn.close()

def bounded_crawl(seed,max_pages=5,seconds=180):
    ctx=mp.get_context("spawn")
    parent,child=ctx.Pipe(duplex=False)
    process=ctx.Process(target=_child,args=(child,seed,max_pages))
    process.start()
    child.close()
    try:
        if not parent.poll(seconds):
            raise TimeoutError("Crawl deadline exceeded")
        ok,result=parent.recv()
        if not ok:
            raise ValueError(result)
        return result
    finally:
        parent.close()
        if process.is_alive():
            process.terminate()
        process.join(5)
        if process.is_alive():
            process.kill()
            process.join()
