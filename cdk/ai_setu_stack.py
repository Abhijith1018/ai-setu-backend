"""
CDK Stack for AI-Setu Translation System
"""
from aws_cdk import (
    Stack,
    Duration,
    RemovalPolicy,
    aws_lambda as lambda_,
    aws_iam as iam,
    aws_logs as logs,
    aws_s3 as s3,
    CfnOutput
)
from constructs import Construct


class AiSetuStack(Stack):
    """Main CDK Stack for AI-Setu"""

    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # S3 Bucket for Ledger-Lock receipts
        ledger_lock_bucket = s3.Bucket(
            self,
            "LedgerLockBucket",
            bucket_name=f"ai-setu-ledger-lock-receipts-{self.account}",
            encryption=s3.BucketEncryption.S3_MANAGED,
            block_public_access=s3.BlockPublicAccess.BLOCK_ALL,
            versioned=True,
            lifecycle_rules=[
                s3.LifecycleRule(
                    id="DeleteOldReceipts",
                    expiration=Duration.days(90),  # Auto-delete after 90 days
                    enabled=True
                )
            ],
            removal_policy=RemovalPolicy.RETAIN,  # Keep bucket on stack deletion
            auto_delete_objects=False
        )

        # Lambda execution role with comprehensive permissions
        lambda_role = iam.Role(
            self,
            "AiSetuLambdaRole",
            assumed_by=iam.ServicePrincipal("lambda.amazonaws.com"),
            description="Execution role for AI-Setu Lambda function",
            managed_policies=[
                iam.ManagedPolicy.from_aws_managed_policy_name(
                    "service-role/AWSLambdaBasicExecutionRole"
                )
            ]
        )

        # Amazon Transcribe permissions
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "transcribe:StartStreamTranscription",
                    "transcribe:StartStreamTranscriptionWebSocket"
                ],
                resources=["*"]
            )
        )

        # Amazon Translate permissions
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "translate:TranslateText"
                ],
                resources=["*"]
            )
        )

        # Amazon Polly permissions
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "polly:SynthesizeSpeech"
                ],
                resources=["*"]
            )
        )

        # Amazon Bedrock permissions - Using Inference Profile
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "bedrock:InvokeModel",
                    "bedrock:InvokeModelWithResponseStream"
                ],
                resources=[
                    "arn:aws:bedrock:us-east-1:465169795126:inference-profile/us.anthropic.claude-3-sonnet-20240229-v1:0",
                    f"arn:aws:bedrock:us-east-1::foundation-model/*"  # Fallback for direct model access
                ]
            )
        )

        # Kinesis Video Streams permissions
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "kinesisvideo:GetDataEndpoint",
                    "kinesisvideo:GetMedia",
                    "kinesisvideo:DescribeStream"
                ],
                resources=["*"]
            )
        )

        # Amazon Connect permissions
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "connect:StartContactStreaming",
                    "connect:StopContactStreaming",
                    "connect:GetContactAttributes",
                    "connect:UpdateContactAttributes"
                ],
                resources=["*"]
            )
        )

        # S3 permissions for Ledger-Lock
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "s3:PutObject",
                    "s3:GetObject",
                    "s3:DeleteObject",
                    "s3:ListBucket"
                ],
                resources=[
                    ledger_lock_bucket.bucket_arn,
                    f"{ledger_lock_bucket.bucket_arn}/*"
                ]
            )
        )

        # SNS permissions for SMS (Ledger-Lock)
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "sns:Publish"
                ],
                resources=["*"]  # SNS SMS doesn't use specific topic ARNs
            )
        )

        # CloudWatch Logs permissions (additional)
        lambda_role.add_to_policy(
            iam.PolicyStatement(
                effect=iam.Effect.ALLOW,
                actions=[
                    "logs:CreateLogGroup",
                    "logs:CreateLogStream",
                    "logs:PutLogEvents"
                ],
                resources=[f"arn:aws:logs:{self.region}:{self.account}:*"]
            )
        )

        # Lambda function
        ai_setu_lambda = lambda_.Function(
            self,
            "AiSetuFunction",
            runtime=lambda_.Runtime.PYTHON_3_10,
            handler="app.lambda_handler",
            code=lambda_.Code.from_asset("../lambda"),
            role=lambda_role,
            timeout=Duration.seconds(300),
            memory_size=512,
            environment={
                "BEDROCK_INFERENCE_PROFILE": "arn:aws:bedrock:us-east-1:465169795126:inference-profile/us.anthropic.claude-3-sonnet-20240229-v1:0",
                "LEDGER_LOCK_BUCKET": ledger_lock_bucket.bucket_name,
                "LOG_LEVEL": "INFO"
            },
            description="AI-Setu real-time translation and AI intervention processor",
            log_retention=logs.RetentionDays.ONE_WEEK
        )

        # Outputs
        CfnOutput(
            self,
            "LambdaFunctionArn",
            value=ai_setu_lambda.function_arn,
            description="ARN of the AI-Setu Lambda function",
            export_name="AiSetuLambdaArn"
        )

        CfnOutput(
            self,
            "LambdaFunctionName",
            value=ai_setu_lambda.function_name,
            description="Name of the AI-Setu Lambda function",
            export_name="AiSetuLambdaName"
        )

        CfnOutput(
            self,
            "LedgerLockBucketName",
            value=ledger_lock_bucket.bucket_name,
            description="S3 bucket for Ledger-Lock receipts",
            export_name="LedgerLockBucketName"
        )

        CfnOutput(
            self,
            "LedgerLockBucketArn",
            value=ledger_lock_bucket.bucket_arn,
            description="ARN of Ledger-Lock S3 bucket",
            export_name="LedgerLockBucketArn"
        )
