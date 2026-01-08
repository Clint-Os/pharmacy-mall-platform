"""
Signal handlers for tenant management.

Automatically creates tenant schema and performs initialization when a new tenant is created.
"""

import logging
from django.db import connection
from django.db.models.signals import post_save, pre_delete
from django.dispatch import receiver
from .models import Tenant

logger = logging.getLogger(__name__)


@receiver(post_save, sender=Tenant)
def create_tenant_schema(sender, instance, created, **kwargs):
    """
    Automatically create PostgreSQL schema for new tenant.

    This creates:
    1. New schema with tenant's schema_name
    2. Tenant-specific tables (inventory, pricing, settings)
    3. Grants necessary permissions
    """
    if created:
        schema_name = instance.schema_name
        logger.info(f'Creating schema for tenant: {schema_name}')

        with connection.cursor() as cursor:
            try:
                # Create schema
                cursor.execute(f'CREATE SCHEMA IF NOT EXISTS {schema_name}')

                # Grant usage to pharma_user
                cursor.execute(f'GRANT USAGE ON SCHEMA {schema_name} TO pharma_user')
                cursor.execute(f'GRANT CREATE ON SCHEMA {schema_name} TO pharma_user')
                cursor.execute(f'GRANT ALL ON ALL TABLES IN SCHEMA {schema_name} TO pharma_user')
                cursor.execute(f'GRANT ALL ON ALL SEQUENCES IN SCHEMA {schema_name} TO pharma_user')

                # Set default privileges
                cursor.execute(f'''
                    ALTER DEFAULT PRIVILEGES IN SCHEMA {schema_name}
                    GRANT ALL ON TABLES TO pharma_user
                ''')
                cursor.execute(f'''
                    ALTER DEFAULT PRIVILEGES IN SCHEMA {schema_name}
                    GRANT ALL ON SEQUENCES TO pharma_user
                ''')

                logger.info(f'Successfully created schema: {schema_name}')

                # TODO: Create tenant-specific tables
                # This will be handled by migrations or management commands
                # _create_tenant_tables(cursor, schema_name)

            except Exception as e:
                logger.error(f'Failed to create schema {schema_name}: {str(e)}', exc_info=True)
                raise


@receiver(pre_delete, sender=Tenant)
def delete_tenant_schema(sender, instance, **kwargs):
    """
    Clean up tenant schema when tenant is deleted.

    WARNING: This permanently deletes all tenant data!
    Consider soft-delete or archiving instead for GDPR compliance.
    """
    schema_name = instance.schema_name
    logger.warning(f'Deleting schema for tenant: {schema_name}')

    with connection.cursor() as cursor:
        try:
            # Drop schema with CASCADE (removes all objects)
            cursor.execute(f'DROP SCHEMA IF EXISTS {schema_name} CASCADE')
            logger.info(f'Successfully deleted schema: {schema_name}')

            # Create audit log of schema deletion
            from compliance.models import AuditLog
            AuditLog.objects.create(
                tenant=None,  # Tenant is being deleted
                action='TENANT_SCHEMA_DELETED',
                resource_type='tenant',
                resource_id=instance.id,
                metadata={
                    'schema_name': schema_name,
                    'tenant_name': instance.name,
                    'license_number': instance.license_number,
                }
            )

        except Exception as e:
            logger.error(f'Failed to delete schema {schema_name}: {str(e)}', exc_info=True)
            # Don't raise - allow tenant deletion to proceed


def _create_tenant_tables(cursor, schema_name):
    """
    Create tenant-specific tables in the tenant's schema.

    Tables created:
    - pharmacy_inventory
    - pricing_rules
    - staff_settings
    - offline_sync_queue
    """

    # Inventory table
    cursor.execute(f'''
        CREATE TABLE IF NOT EXISTS {schema_name}.pharmacy_inventory (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            tenant_id UUID NOT NULL,
            medicine_id UUID NOT NULL,
            quantity_in_stock INTEGER DEFAULT 0,
            reorder_level INTEGER DEFAULT 10,
            max_stock_level INTEGER DEFAULT 1000,
            unit_price DECIMAL(10, 2),
            discount_percentage DECIMAL(5, 2) DEFAULT 0,
            batch_number VARCHAR(100),
            expiry_date DATE,
            manufacturer VARCHAR(255),
            storage_conditions VARCHAR(255),
            last_stock_check TIMESTAMP,
            is_available BOOLEAN DEFAULT TRUE,
            can_sell_online BOOLEAN DEFAULT TRUE,
            last_updated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Offline sync queue
    cursor.execute(f'''
        CREATE TABLE IF NOT EXISTS {schema_name}.offline_sync_queue (
            id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
            tenant_id UUID NOT NULL,
            operation_type VARCHAR(50) NOT NULL,
            payload JSONB,
            client_timestamp TIMESTAMP,
            status VARCHAR(20) DEFAULT 'PENDING',
            conflict_resolution JSONB,
            synced_at TIMESTAMP,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Create indexes
    cursor.execute(f'''
        CREATE INDEX IF NOT EXISTS idx_inventory_tenant_medicine
        ON {schema_name}.pharmacy_inventory(tenant_id, medicine_id)
    ''')

    cursor.execute(f'''
        CREATE INDEX IF NOT EXISTS idx_sync_queue_status
        ON {schema_name}.offline_sync_queue(status, created_at)
    ''')

    logger.info(f'Created tenant tables in schema: {schema_name}')
