"""
163_kubernetes_deploy.py
Generate and apply k8s manifests: Deployment, Service, Ingress
Run: python 163_kubernetes_deploy.py apply
     python 163_kubernetes_deploy.py delete
     python 163_kubernetes_deploy.py yaml # just print YAML

Requires: ~/.kube/config with cluster access
"""
import sys
import yaml
from typing import Dict, Any
from kubernetes import client, config, utils
from kubernetes.client.rest import ApiException

APP_NAME = "flask-api"
NAMESPACE = "default"
IMAGE = "kennethreitz/httpbin:latest" # public test image with / endpoint
DOMAIN = "api.example.com" # change to your domain or localhost for minikube

# ==================== MANIFEST GENERATORS ====================
def deployment_manifest() -> Dict[str, Any]:
    """Deployment: runs pods + rolling updates"""
    return {
        "apiVersion": "apps/v1",
        "kind": "Deployment",
        "metadata": {
            "name": APP_NAME,
            "labels": {"app": APP_NAME},
        },
        "spec": {
            "replicas": 2,
            "selector": {"matchLabels": {"app": APP_NAME}},
            "strategy": {"type": "RollingUpdate", "rollingUpdate": {"maxSurge": 1, "maxUnavailable": 0}},
            "template": {
                "metadata": {"labels": {"app": APP_NAME}},
                "spec": {
                    "containers": [{
                        "name": APP_NAME,
                        "image": IMAGE,
                        "ports": [{"containerPort": 80, "name": "http"}],
                        "env": [{"name": "ENV", "value": "prod"}],
                        "resources": {
                            "requests": {"cpu": "100m", "memory": "128Mi"},
                            "limits": {"cpu": "500m", "memory": "512Mi"},
                        },
                        "livenessProbe": {
                            "httpGet": {"path": "/", "port": "http"},
                            "initialDelaySeconds": 5,
                            "periodSeconds": 10,
                        },
                        "readinessProbe": {
                            "httpGet": {"path": "/", "port": "http"},
                            "initialDelaySeconds": 3,
                            "periodSeconds": 5,
                        },
                    }]
                }
            }
        }
    }

def service_manifest() -> Dict[str, Any]:
    """Service: stable ClusterIP + DNS for Deployment pods"""
    return {
        "apiVersion": "v1",
        "kind": "Service",
        "metadata": {
            "name": APP_NAME,
            "labels": {"app": APP_NAME},
        },
        "spec": {
            "type": "ClusterIP", # Use LoadBalancer for cloud, NodePort for minikube
            "ports": [{
                "port": 80,
                "targetPort": "http",
                "protocol": "TCP",
                "name": "http"
            }],
            "selector": {"app": APP_NAME},
        }
    }

def ingress_manifest() -> Dict[str, Any]:
    """Ingress: HTTP routing from domain -> Service. Needs ingress controller installed."""
    return {
        "apiVersion": "networking.k8s.io/v1",
        "kind": "Ingress",
        "metadata": {
            "name": APP_NAME,
            "annotations": {
                "kubernetes.io/ingress.class": "nginx", # or traefik
                "cert-manager.io/cluster-issuer": "letsencrypt-prod", # if using cert-manager
            },
        },
        "spec": {
            "tls": [{
                "hosts": [DOMAIN],
                "secretName": f"{APP_NAME}-tls"
            }],
            "rules": [{
                "host": DOMAIN,
                "http": {
                    "paths": [{
                        "path": "/",
                        "pathType": "Prefix",
                        "backend": {
                            "service": {
                                "name": APP_NAME,
                                "port": {"number": 80}
                            }
                        }
                    }]
                }
            }]
        }
    }

def all_manifests():
    return [deployment_manifest(), service_manifest(), ingress_manifest()]

# ==================== K8S CLIENT OPS ====================
def get_k8s_client():
    """Load kubeconfig and return api client"""
    try:
        config.load_kube_config() # uses ~/.kube/config
        return client.ApiClient()
    except Exception as e:
        print(f"Failed to load kubeconfig: {e}")
        print("Run 'kubectl get nodes' to verify cluster access")
        sys.exit(1)

def apply_manifests():
    """Create/update Deployment, Service, Ingress"""
    k8s_client = get_k8s_client()
    for manifest in all_manifests():
        kind = manifest["kind"]
        name = manifest["metadata"]["name"]
        try:
            utils.create_from_dict(k8s_client, manifest, namespace=NAMESPACE)
            print(f"Applied {kind} {name}")
        except utils.FailToCreateError as e:
            # Already exists - try patch/replace
            if any("already exists" in str(api_err) for api_err in e.api_exceptions):
                print(f"{kind} {name} exists, patching...")
                patch_manifest(k8s_client, manifest)
            else:
                print(f"Failed to apply {kind} {name}: {e}")
        except ApiException as e:
            print(f"API error {kind} {name}: {e.reason}")

def patch_manifest(k8s_client, manifest: Dict):
    """Patch existing resource"""
    kind = manifest["kind"]
    name = manifest["metadata"]["name"]
    try:
        if kind == "Deployment":
            client.AppsV1Api(k8s_client).patch_namespaced_deployment(
                name, NAMESPACE, manifest
            )
        elif kind == "Service":
            client.CoreV1Api(k8s_client).patch_namespaced_service(
                name, NAMESPACE, manifest
            )
        elif kind == "Ingress":
            client.NetworkingV1Api(k8s_client).patch_namespaced_ingress(
                name, NAMESPACE, manifest
            )
        print(f"Patched {kind} {name}")
    except ApiException as e:
        print(f"Patch failed {kind} {name}: {e.reason}")

def delete_manifests():
    """Delete all resources in reverse order"""
    k8s_client = get_k8s_client()
    # Delete Ingress -> Service -> Deployment
    for manifest in reversed(all_manifests()):
        kind = manifest["kind"]
        name = manifest["metadata"]["name"]
        try:
            if kind == "Deployment":
                client.AppsV1Api(k8s_client).delete_namespaced_deployment(name, NAMESPACE)
            elif kind == "Service":
                client.CoreV1Api(k8s_client).delete_namespaced_service(name, NAMESPACE)
            elif kind == "Ingress":
                client.NetworkingV1Api(k8s_client).delete_namespaced_ingress(name, NAMESPACE)
            print(f"Deleted {kind} {name}")
        except ApiException as e:
            if e.status == 404:
                print(f"{kind} {name} not found")
            else:
                print(f"Delete failed {kind} {name}: {e.reason}")

def print_yaml():
    """Print manifests as YAML for kubectl or GitOps"""
    for m in all_manifests():
        print("---")
        print(yaml.dump(m, sort_keys=False))

# ==================== MAIN ====================
if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python 163_kubernetes_deploy.py [apply|delete|yaml]")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "apply":
        apply_manifests()
    elif cmd == "delete":
        delete_manifests()
    elif cmd == "yaml":
        print_yaml()
    else:
        print("Unknown command")