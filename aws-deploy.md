# AWS Deployment Guide

## Prerequisites

- AWS CLI configured
- Docker installed locally
- ECR repository created

## Steps

1. Build and push Docker image:
   ```bash
   aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account>.dkr.ecr.us-east-1.amazonaws.com
   docker build -t url-shortener .
   docker tag url-shortener:latest <account>.dkr.ecr.us-east-1.amazonaws.com/url-shortener:latest
   docker push <account>.dkr.ecr.us-east-1.amazonaws.com/url-shortener:latest
   ```

2. Create RDS MySQL instance and ElastiCache Redis cluster

3. Launch EC2 instance:
   - AMI: Amazon Linux 2
   - Instance type: t3.micro (for dev)
   - Security group: Allow 80, 443, 22

4. SSH into EC2 and run:
   ```bash
   sudo yum update -y
   sudo amazon-linux-extras install docker
   sudo service docker start
   sudo usermod -a -G docker ec2-user

   # Logout and login again

   aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin <account>.dkr.ecr.us-east-1.amazonaws.com
   docker run -d -p 80:8000 --env DATABASE_URL=mysql+pymysql://user:password@rds-endpoint/url_shortener --env REDIS_URL=redis://elasticache-endpoint:6379 <account>.dkr.ecr.us-east-1.amazonaws.com/url-shortener:latest
   ```

5. Set up monitoring with CloudWatch

## Scaling

- Use Auto Scaling Group
- Place behind ALB
- Use RDS read replicas
- Redis cluster mode