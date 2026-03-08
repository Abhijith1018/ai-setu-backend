#!/usr/bin/env python3
"""
AWS CDK App for AI-Setu Translation System
"""
import aws_cdk as cdk
from ai_setu_stack import AiSetuStack

app = cdk.App()

AiSetuStack(
    app,
    "AiSetuStack",
    description="AI-Setu Real-time Translation and AI Intervention System",
    env=cdk.Environment(
        account=app.node.try_get_context("account"),
        region=app.node.try_get_context("region") or "us-east-1"
    )
)

app.synth()
