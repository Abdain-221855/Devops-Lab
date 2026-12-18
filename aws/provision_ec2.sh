#!/usr/bin/env bash
# Provision a least-privilege EC2 host for the stack using the AWS CLI.
# Run from a machine with AWS credentials:  bash aws/provision_ec2.sh <your-public-ip>/32
# Outputs the instance public IP. Requires: aws cli v2, an existing default VPC.
set -euo pipefail
ADMIN_CIDR="${1:?usage: provision_ec2.sh <admin-ip>/32}"
REGION="${AWS_REGION:-us-east-1}"
KEY_NAME="${KEY_NAME:-airline-key}"
SG_NAME="airline-sg"
INSTANCE_TYPE="${INSTANCE_TYPE:-t3.small}"

aws ec2 create-key-pair --region "$REGION" --key-name "$KEY_NAME" \
  --query KeyMaterial --output text > "$KEY_NAME.pem"
chmod 400 "$KEY_NAME.pem"

SG_ID=$(aws ec2 create-security-group --region "$REGION" --group-name "$SG_NAME" \
  --description "Airline satisfaction stack: SSH from admin, HTTP/HTTPS public" --query GroupId --output text)
aws ec2 authorize-security-group-ingress --region "$REGION" --group-id "$SG_ID" --protocol tcp --port 22  --cidr "$ADMIN_CIDR"
aws ec2 authorize-security-group-ingress --region "$REGION" --group-id "$SG_ID" --protocol tcp --port 80  --cidr 0.0.0.0/0
aws ec2 authorize-security-group-ingress --region "$REGION" --group-id "$SG_ID" --protocol tcp --port 443 --cidr 0.0.0.0/0
# Port 8000 (direct PHP API) is intentionally NOT opened: the browser reaches the API via Nginx on :80.

AMI=$(aws ssm get-parameter --region "$REGION" \
  --name /aws/service/canonical/ubuntu/server/24.04/stable/current/amd64/hvm/ebs-gp3/ami-id \
  --query Parameter.Value --output text)

INSTANCE_ID=$(aws ec2 run-instances --region "$REGION" --image-id "$AMI" --instance-type "$INSTANCE_TYPE" \
  --key-name "$KEY_NAME" --security-group-ids "$SG_ID" \
  --block-device-mappings 'DeviceName=/dev/sda1,Ebs={VolumeSize=20,VolumeType=gp3}' \
  --user-data file://aws/ec2_bootstrap.sh \
  --tag-specifications 'ResourceType=instance,Tags=[{Key=Name,Value=airline-satisfaction}]' \
  --query 'Instances[0].InstanceId' --output text)
aws ec2 wait instance-running --region "$REGION" --instance-ids "$INSTANCE_ID"
IP=$(aws ec2 describe-instances --region "$REGION" --instance-ids "$INSTANCE_ID" \
  --query 'Reservations[0].Instances[0].PublicIpAddress' --output text)
echo "Instance: $INSTANCE_ID  Public IP: $IP"
echo "The instance is installing Docker and starting the stack (takes ~5-8 minutes)."
echo "Live URL (once ready): http://$IP/      API health: http://$IP/api/health"
echo "Boot log: ssh -i $KEY_NAME.pem ubuntu@$IP 'tail -f /var/log/airline-bootstrap.log'"
