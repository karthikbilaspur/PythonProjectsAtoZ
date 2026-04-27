"""
200_chaos_engineering.py - Chaos Monkey: randomly kill pods in k8s

Picks random pods from specified namespaces/labels and deletes them.
Tests if your deployments/services self-heal. Includes dry-run, rate limits.
Run: pip install kubernetes
     export KUBECONFIG=~/.kube/config
     python 200_chaos_engineering.py --namespace=prod --label=app=web --dry-run
     python 200_chaos_engineering.py --namespace=prod --label=app=web --interval=60
"""
import argparse
import random
import time
import signal
import sys
from datetime import datetime
from kubernetes import client, config
from kubernetes.client.rest import ApiException

# --- 1. Safety: kill switch ---
RUNNING = True
def handle_sig(sig, frame):
    global RUNNING
    print("\nStopping chaos monkey...")
    RUNNING = False
signal.signal(signal.SIGINT, handle_sig)
signal.signal(signal.SIGTERM, handle_sig)

def parse_args():
    p = argparse.ArgumentParser(description="Chaos Monkey for K8s")
    p.add_argument("--namespace", default="default", help="Target namespace")
    p.add_argument("--label", default="", help="Label selector, e.g. app=web,tier=fe")
    p.add_argument("--max-kill", type=int, default=1, help="Max pods per interval")
    p.add_argument("--interval", type=int, default=0, help="Seconds between runs. 0=once")
    p.add_argument("--dry-run", action="store_true", help="Print actions, no delete")
    p.add_argument("--exclude", default="", help="Label to exclude, e.g. chaos=exempt")
    p.add_argument("--kubeconfig", default=None, help="Path to kubeconfig")
    return p.parse_args()

def get_victims(v1: client.CoreV1Api, ns: str, label_sel: str, exclude_sel: str):
    """List pods matching label, filter excluded, return candidate list."""
    try:
        pods = v1.list_namespaced_pod(namespace=ns, label_selector=label_sel).items
    except ApiException as e:
        print(f"Error listing pods: {e}")
        return []

    victims = []
    for p in pods:
        phase = p.status.phase
        labels = p.metadata.labels or {}
        # Skip non-running, excluded, or already terminating
        if phase != "Running" or p.metadata.deletion_timestamp:
            continue
        if exclude_sel and all(labels.get(k) == v for k, v in 
                               [kv.split('=') for kv in exclude_sel.split(',')]):
            continue
        victims.append(p)
    return victims

def kill_pod(v1: client.CoreV1Api, pod, dry_run: bool):
    """Delete a pod. Returns True if deleted or would delete."""
    name, ns = pod.metadata.name, pod.metadata.namespace
    ts = datetime.now().strftime("%H:%M:%S")
    if dry_run:
        print(f"[{ts}] DRY-RUN: would delete pod {ns}/{name}")
        return True
    try:
        v1.delete_namespaced_pod(name=name, namespace=ns, grace_period_seconds=0)
        print(f"[{ts}] KILLED: {ns}/{name}")
        return True
    except ApiException as e:
        print(f"[{ts}] ERROR deleting {ns}/{name}: {e.reason}")
        return False

def chaos_loop(args):
    """Main loop: pick victims, kill up to max_kill, sleep."""
    # Load kubeconfig: in-cluster or local
    try:
        if args.kubeconfig:
            config.load_kube_config(config_file=args.kubeconfig)
        else:
            config.load_kube_config()  # auto: in-cluster or ~/.kube/config
    except Exception:
        config.load_incluster_config() # fallback for pod
    v1 = client.CoreV1Api()

    print(f"Chaos Monkey start: ns={args.namespace} label='{args.label}' "
          f"max_kill={args.max_kill} interval={args.interval}s dry_run={args.dry_run}")

    while RUNNING:
        victims = get_victims(v1, args.namespace, args.label, args.exclude)
        if not victims:
            print(f"[{datetime.now().strftime('%H:%M:%S')}] No eligible pods found")
        else:
            k = min(args.max_kill, len(victims))
            targets = random.sample(victims, k)
            print(f"[{datetime.now().strftime('%H:%M:%S')}] "
                  f"Found {len(victims)} pods, killing {k}: {[p.metadata.name for p in targets]}")
            for p in targets:
                kill_pod(v1, p, args.dry_run)
                if not RUNNING: break

        if args.interval <= 0 or not RUNNING:
            break
        time.sleep(args.interval)

    print("Chaos Monkey stopped.")

if __name__ == "__main__":
    args = parse_args()
    chaos_loop(args)
    