resource "aws_security_group" "backend" {
  name        = "${local.name}-backend"
  description = "Backend EC2 instance: HTTPS/HTTP in, restricted SSH, everything out"
  vpc_id      = aws_vpc.main.id

  ingress {
    description = "HTTP (behind CloudFront)"
    from_port   = 80
    to_port     = 80
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    description = "SSH — restricted to the operator's own address"
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = [var.ssh_allowed_cidr]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = { Name = "${local.name}-backend" }
}

resource "aws_security_group" "rds" {
  name        = "${local.name}-rds"
  description = "RDS: only reachable from the backend security group"
  vpc_id      = aws_vpc.main.id

  ingress {
    description     = "PostgreSQL from the backend only"
    from_port       = 5432
    to_port         = 5432
    protocol        = "tcp"
    security_groups = [aws_security_group.backend.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = { Name = "${local.name}-rds" }
}
