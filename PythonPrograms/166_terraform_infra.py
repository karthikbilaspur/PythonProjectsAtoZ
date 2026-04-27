"""
166_terraform_infra.py
Use Python + Terraform to spin up AWS EC2
Run: python 166_terraform_infra.py up
     python 166_terraform_infra.py down
     python 166_terraform_infra.py output

Requires: terraform CLI, AWS credentials via env vars or ~/.aws/credentials
"""
import sys
import json
import time
from pathlib import Path
from typing import Dict, Any
from python_terraform import Terraform, IsFlagged, IsNotFlagged
import boto3

PROJECT_NAME = "py-terraform-demo"
WORKDIR = Path("./terraform_workspace")
WORKDIR.mkdir(exist_ok=True)

# ==================== TERRAFORM CONFIG GENERATOR ====================
def generate_tf_config(
    instance_type: str = "t3.micro",
    ami_id: str = "", # empty = use data source for latest Amazon Linux 2023
    key_name: str = "",
    tags: Dict[str, str] = None,
) -> Dict[str, Any]:
    """Generate main.tf.json content"""
    if tags is None:
        tags = {"Project": PROJECT_NAME, "ManagedBy": "python-terraform"}

    config = {
        "terraform": {
            "required_providers": {
                "aws": {
                    "source": "hashicorp/aws",
                    "version": "~> 5.0"
                }
            }
        },
        "provider": {
            "aws": {
                "region": "us-east-1"
            }
        },
        "data": {
            "aws_ami": {
                "amazon_linux_2023": {
                    "most_recent": True,
                    "owners": ["amazon"],
                    "filter": [{
                        "name": "name",
                        "values": ["al2023-ami-*-x86_64"]
                    }]
                }
            },
            "aws_vpc": {
                "default": {"default": True}
            },
            "aws_subnets": {
                "default": {
                    "filter": [{
                        "name": "vpc-id",
                        "values": ["${data.aws_vpc.default.id}"]
                    }]
                }
            }
        },
        "resource": {
            "aws_security_group": {
                "ec2_sg": {
                    "name": f"{PROJECT_NAME}-sg",
                    "description": "Allow SSH and HTTP",
                    "vpc_id": "${data.aws_vpc.default.id}",
                    "ingress": [
                        {
                            "description": "SSH",
                            "from_port": 22,
                            "to_port": 22,
                            "protocol": "tcp",
                            "cidr_blocks": ["0.0.0.0/0"] # tighten in prod
                        },
                        {
                            "description": "HTTP",
                            "from_port": 80,
                            "to_port": 80,
                            "protocol": "tcp",
                            "cidr_blocks": ["0.0.0.0/0"]
                        }
                    ],
                    "egress": [{
                        "from_port": 0,
                        "to_port": 0,
                        "protocol": "-1",
                        "cidr_blocks": ["0.0.0.0/0"]
                    }],
                    "tags": tags
                }
            },
            "aws_instance": {
                "server": {
                    "ami": ami_id if ami_id else "${data.aws_ami.amazon_linux_2023.id}",
                    "instance_type": instance_type,
                    "subnet_id": "${element(data.aws_subnets.default.ids, 0)}",
                    "vpc_security_group_ids": ["${aws_security_group.ec2_sg.id}"],
                    "key_name": key_name if key_name else None,
                    "user_data": """#!/bin/bash
yum update -y
yum install -y httpd
systemctl start httpd
systemctl enable httpd
echo "<h1>Deployed via Python + Terraform</h1>" > /var/www/html/index.html
""",
                    "tags": {**tags, "Name": f"{PROJECT_NAME}-ec2"},
                }
            }
        },
        "output": {
            "instance_id": {"value": "${aws_instance.server.id}"},
            "public_ip": {"value": "${aws_instance.server.public_ip}"},
            "public_dns": {"value": "${aws_instance.server.public_dns}"},
        }
    }
    return config

# ==================== TERRAFORM WRAPPER ====================
class InfraManager:
    def __init__(self, workdir: Path = WORKDIR):
        self.tf = Terraform(working_dir=str(workdir))
        self.workdir = workdir

    def write_config(self, config: Dict[str, Any]):
        tf_file = self.workdir / "main.tf.json"
        tf_file.write_text(json.dumps(config, indent=2))
        print(f"Wrote {tf_file}")

    def init(self):
        print("Running terraform init...")
        ret, stdout, stderr = self.tf.init(capture_output=False)
        if ret!= 0:
            raise RuntimeError(f"terraform init failed: {stderr}")

    def plan(self):
        print("Running terraform plan...")
        ret, stdout, stderr = self.tf.plan(no_color=IsFlagged, capture_output=False)
        if ret!= 0:
            raise RuntimeError(f"terraform plan failed: {stderr}")

    def apply(self, auto_approve=True):
        print("Running terraform apply...")
        ret, stdout, stderr = self.tf.apply(
            skip_plan=True,
            capture_output=False,
            auto_approve=IsFlagged if auto_approve else IsNotFlagged
        )
        if ret!= 0:
            raise RuntimeError(f"terraform apply failed: {stderr}")
        print("Apply complete")

    def destroy(self, auto_approve=True):
        print("Running terraform destroy...")
        ret, stdout, stderr = self.tf.destroy(
            capture_output=False,
            auto_approve=IsFlagged if auto_approve else IsNotFlagged
        )
        if ret!= 0:
            raise RuntimeError(f"terraform destroy failed: {stderr}")
        print("Destroy complete")

    def output(self) -> Dict[str, str]:
        ret, out, err = self.tf.output()
        if ret!= 0:
            raise RuntimeError(f"terraform output failed: {err}")
        return out

    def wait_for_ssh(self, ip: str, timeout=300):
        """Wait until EC2 SSH port is open using boto3"""
        print(f"Waiting for SSH on {ip}...")
        ec2 = boto3.client("ec2")
        start = time.time()
        while time.time() - start < timeout:
            try:
                import socket
                with socket.create_connection((ip, 22), timeout=5):
                    print("SSH ready")
                    return
            except Exception:
                time.sleep(5)
        raise TimeoutError(f"SSH not ready after {timeout}s")

# ==================== CLI ====================
def cmd_up():
    mgr = InfraManager()
    cfg = generate_tf_config(
        instance_type="t3.micro",
        tags={"Project": PROJECT_NAME, "Env": "dev"}
    )
    mgr.write_config(cfg)
    mgr.init()
    mgr.plan()
    mgr.apply()

    outputs = mgr.output()
    ip = outputs["public_ip"]["value"]
    dns = outputs["public_dns"]["value"]
    print(f"\nInstance ready: {outputs['instance_id']['value']}")
    print(f"Public IP: {ip}")
    print(f"URL: http://{dns}")
    mgr.wait_for_ssh(ip)

def cmd_down():
    mgr = InfraManager()
    mgr.destroy()

def cmd_output():
    mgr = InfraManager()
    out = mgr.output()
    print(json.dumps(out, indent=2))

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python 166_terraform_infra.py [up|down|output]")
        sys.exit(1)

    cmd = sys.argv[1]
    if cmd == "up":
        cmd_up()
    elif cmd == "down":
        cmd_down()
    elif cmd == "output":
        cmd_output()
    else:
        print("Unknown command")