"""Webhook listener for SaaS integrations (Stripe, HubSpot)."""
from typing import Dict, Any, Optional, Callable
import logging
from fastapi import FastAPI, Request, HTTPException, Header
from fastapi.responses import JSONResponse
import hmac
import hashlib

from backend.config.settings import settings
from backend.services.streaming.kafka_producer import KafkaProducer
from backend.utils.monitoring import DataQualityMonitor

logger = logging.getLogger(__name__)


class WebhookListener:
    """Webhook listener for SaaS integrations."""
    
    def __init__(
        self,
        kafka_producer: Optional[KafkaProducer] = None,
        webhook_secret: Optional[str] = None
    ):
        """
        Initialize webhook listener.
        
        Args:
            kafka_producer: Kafka producer for publishing webhook events
            webhook_secret: Secret for webhook signature verification
        """
        self.app = FastAPI(title="Webhook Listener")
        self.kafka_producer = kafka_producer or KafkaProducer()
        self.webhook_secret = webhook_secret or settings.webhook_secret
        self.monitor = DataQualityMonitor()
        
        self._setup_routes()
    
    def _setup_routes(self):
        """Setup webhook routes."""
        
        @self.app.post("/webhooks/stripe")
        async def stripe_webhook(request: Request, stripe_signature: Optional[str] = Header(None)):
            """Handle Stripe webhooks."""
            try:
                body = await request.body()
                event_data = await request.json()
                
                # Verify webhook signature
                if self.webhook_secret:
                    if not self._verify_stripe_signature(
                        body,
                        stripe_signature,
                        self.webhook_secret
                    ):
                        raise HTTPException(status_code=401, detail="Invalid signature")
                
                # Publish to Kafka
                self.kafka_producer.produce(
                    topic="webhooks_stripe",
                    value=event_data,
                    key=event_data.get("id"),
                    source="stripe_webhook"
                )
                
                self.monitor.record_event_processed("stripe_webhook", status="success")
                
                return JSONResponse({"status": "ok"})
                
            except Exception as e:
                logger.error(f"Error processing Stripe webhook: {e}")
                self.monitor.record_event_processed("stripe_webhook", status="error")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.post("/webhooks/hubspot")
        async def hubspot_webhook(request: Request, x_hubspot_signature: Optional[str] = Header(None)):
            """Handle HubSpot webhooks."""
            try:
                event_data = await request.json()
                
                # Verify webhook signature if provided
                if self.webhook_secret and x_hubspot_signature:
                    if not self._verify_hubspot_signature(
                        event_data,
                        x_hubspot_signature,
                        self.webhook_secret
                    ):
                        raise HTTPException(status_code=401, detail="Invalid signature")
                
                # Publish to Kafka
                self.kafka_producer.produce(
                    topic="webhooks_hubspot",
                    value=event_data,
                    key=str(event_data.get("eventId")),
                    source="hubspot_webhook"
                )
                
                self.monitor.record_event_processed("hubspot_webhook", status="success")
                
                return JSONResponse({"status": "ok"})
                
            except Exception as e:
                logger.error(f"Error processing HubSpot webhook: {e}")
                self.monitor.record_event_processed("hubspot_webhook", status="error")
                raise HTTPException(status_code=500, detail=str(e))
        
        @self.app.get("/health")
        async def health():
            """Health check endpoint."""
            return JSONResponse({"status": "healthy"})
    
    def _verify_stripe_signature(
        self,
        payload: bytes,
        signature: str,
        secret: str
    ) -> bool:
        """Verify Stripe webhook signature."""
        try:
            expected_sig = hmac.new(
                secret.encode(),
                payload,
                hashlib.sha256
            ).hexdigest()
            return hmac.compare_digest(signature, expected_sig)
        except Exception as e:
            logger.error(f"Error verifying Stripe signature: {e}")
            return False
    
    def _verify_hubspot_signature(
        self,
        payload: Dict[str, Any],
        signature: str,
        secret: str
    ) -> bool:
        """Verify HubSpot webhook signature."""
        # HubSpot signature verification logic
        # This is a simplified version - adjust based on HubSpot's actual implementation
        try:
            import json
            payload_str = json.dumps(payload, sort_keys=True)
            expected_sig = hmac.new(
                secret.encode(),
                payload_str.encode(),
                hashlib.sha256
            ).hexdigest()
            return hmac.compare_digest(signature, expected_sig)
        except Exception as e:
            logger.error(f"Error verifying HubSpot signature: {e}")
            return False
    
    def run(self, host: str = "0.0.0.0", port: int = None):
        """Run the webhook listener server."""
        import uvicorn
        port = port or settings.webhook_port
        uvicorn.run(self.app, host=host, port=port)

