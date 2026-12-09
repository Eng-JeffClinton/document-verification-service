data "aws_ami" "al2023_arm" {
  most_recent = true
  owners      = ["amazon"]
  filter {
    name   = "name"
    values = ["al2023-ami-*-arm64"]
  }
}

# Installs Docker only — this provisions a capable instance, it does not
# deploy the application. Pulling and running the backend image (from ECR,
# pushed by CI) is a separate deploy step (SSM Run Command, CodeDeploy, or
# simply `docker compose pull && up` over SSH), intentionally not Terraform's
# job: infrastructure and deployment are different concerns, and baking a
# specific image tag into this config would mean re-applying Terraform for
# every release.
locals {
  backend_user_data = <<-EOF
    #!/bin/bash
    dnf install -y docker
    systemctl enable --now docker
    usermod -aG docker ec2-user
  EOF
}

resource "aws_instance" "backend" {
  ami                         = data.aws_ami.al2023_arm.id
  instance_type               = var.ec2_instance_type
  subnet_id                   = aws_subnet.public[0].id
  vpc_security_group_ids      = [aws_security_group.backend.id]
  iam_instance_profile        = aws_iam_instance_profile.backend.name
  key_name                    = var.ec2_key_pair_name
  associate_public_ip_address = true
  user_data                   = local.backend_user_data

  root_block_device {
    volume_size = 20
    encrypted   = true
  }

  tags = { Name = "${local.name}-backend" }
}
