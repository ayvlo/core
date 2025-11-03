"""Transaction Manager - Rollback capability for actions."""
from typing import Dict, List, Any, Optional
import logging
import uuid
from datetime import datetime

logger = logging.getLogger(__name__)


class TransactionManager:
    """Transaction manager for rollback capability."""
    
    def __init__(self):
        """Initialize transaction manager."""
        self.transactions: Dict[str, Dict[str, Any]] = {}
        logger.info("Initialized TransactionManager")
    
    async def begin_transaction(self) -> Dict[str, Any]:
        """
        Begin a new transaction.
        
        Returns:
            Transaction dictionary with id and metadata
        """
        transaction_id = str(uuid.uuid4())
        
        transaction = {
            'id': transaction_id,
            'status': 'active',
            'started_at': datetime.utcnow().isoformat(),
            'actions': [],
            'rollback_handlers': []
        }
        
        self.transactions[transaction_id] = transaction
        
        logger.debug(f"Started transaction: {transaction_id}")
        
        return transaction
    
    async def commit_transaction(self, transaction: Dict[str, Any]):
        """
        Commit a transaction.
        
        Args:
            transaction: Transaction to commit
        """
        transaction_id = transaction.get('id')
        
        if transaction_id not in self.transactions:
            logger.warning(f"Transaction {transaction_id} not found")
            return
        
        transaction['status'] = 'committed'
        transaction['committed_at'] = datetime.utcnow().isoformat()
        
        logger.debug(f"Committed transaction: {transaction_id}")
        
        # Clean up after some time (in production, use proper cleanup)
    
    async def rollback_transaction(self, transaction: Dict[str, Any]):
        """
        Rollback a transaction.
        
        Args:
            transaction: Transaction to rollback
        """
        transaction_id = transaction.get('id')
        
        if transaction_id not in self.transactions:
            logger.warning(f"Transaction {transaction_id} not found")
            return
        
        # Execute rollback handlers in reverse order
        rollback_handlers = transaction.get('rollback_handlers', [])
        
        for handler in reversed(rollback_handlers):
            try:
                if callable(handler):
                    await handler()
                elif isinstance(handler, dict):
                    # Handler with params
                    handler_func = handler.get('func')
                    handler_params = handler.get('params', {})
                    if callable(handler_func):
                        await handler_func(**handler_params)
            except Exception as e:
                logger.error(f"Error executing rollback handler: {e}")
        
        transaction['status'] = 'rolled_back'
        transaction['rolled_back_at'] = datetime.utcnow().isoformat()
        
        logger.warning(f"Rolled back transaction: {transaction_id}")
    
    def register_rollback_handler(
        self,
        transaction: Dict[str, Any],
        handler: callable,
        params: Optional[Dict[str, Any]] = None
    ):
        """
        Register a rollback handler for a transaction.
        
        Args:
            transaction: Transaction to register handler for
            handler: Rollback handler function
            params: Optional parameters for handler
        """
        if 'rollback_handlers' not in transaction:
            transaction['rollback_handlers'] = []
        
        if params:
            transaction['rollback_handlers'].append({
                'func': handler,
                'params': params
            })
        else:
            transaction['rollback_handlers'].append(handler)
        
        logger.debug(f"Registered rollback handler for transaction {transaction.get('id')}")

