"""Initial migration - create all tables

Revision ID: 001_initial
Revises: 
Create Date: 2024-12-19

"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa


revision: str = '001_initial'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Create postmen table
    op.create_table(
        'postmen',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('employee_id', sa.String(20), unique=True, nullable=False, index=True),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('name', sa.String(100), nullable=False),
        sa.Column('phone', sa.String(15), nullable=False),
        sa.Column('post_office_code', sa.String(10), nullable=False, index=True),
        sa.Column('beat_area', sa.String(100)),
        sa.Column('is_active', sa.Boolean, default=True),
        sa.Column('is_on_duty', sa.Boolean, default=False),
        sa.Column('last_known_lat', sa.String(20)),
        sa.Column('last_known_lng', sa.String(20)),
        sa.Column('last_location_update', sa.DateTime),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    
    # Create parcels table
    op.create_table(
        'parcels',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('tracking_number', sa.String(20), unique=True, nullable=False, index=True),
        sa.Column('barcode', sa.String(50), index=True),
        sa.Column('postman_id', sa.String(36), sa.ForeignKey('postmen.id'), index=True),
        sa.Column('assigned_date', sa.DateTime, index=True),
        sa.Column('delivery_sequence', sa.Integer),
        sa.Column('recipient_name', sa.String(100), nullable=False),
        sa.Column('recipient_phone', sa.String(15)),
        sa.Column('recipient_address', sa.Text, nullable=False),
        sa.Column('recipient_pincode', sa.String(6), nullable=False, index=True),
        sa.Column('address_lat', sa.Float),
        sa.Column('address_lng', sa.Float),
        sa.Column('customer_pin_lat', sa.Float),
        sa.Column('customer_pin_lng', sa.Float),
        sa.Column('customer_pin_accuracy', sa.Float),
        sa.Column('has_customer_pin', sa.Boolean, default=False),
        sa.Column('status', sa.String(20), nullable=False, default='PENDING', index=True),
        sa.Column('weight_grams', sa.Integer),
        sa.Column('parcel_type', sa.String(50)),
        sa.Column('cod_amount', sa.Float, default=0),
        sa.Column('is_cod', sa.Boolean, default=False),
        sa.Column('out_for_delivery_at', sa.DateTime),
        sa.Column('delivered_at', sa.DateTime),
        sa.Column('failed_at', sa.DateTime),
        sa.Column('failure_reason', sa.String(255)),
        sa.Column('last_sync_timestamp', sa.DateTime),
        sa.Column('client_update_id', sa.String(36)),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )
    
    # Create delivery_status_history table
    op.create_table(
        'delivery_status_history',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('parcel_id', sa.String(36), sa.ForeignKey('parcels.id'), nullable=False, index=True),
        sa.Column('previous_status', sa.String(20)),
        sa.Column('new_status', sa.String(20), nullable=False),
        sa.Column('changed_by_postman_id', sa.String(36), sa.ForeignKey('postmen.id')),
        sa.Column('lat', sa.Float),
        sa.Column('lng', sa.Float),
        sa.Column('notes', sa.Text),
        sa.Column('failure_reason', sa.String(255)),
        sa.Column('client_timestamp', sa.DateTime),
        sa.Column('server_timestamp', sa.DateTime, server_default=sa.func.now()),
        sa.Column('client_update_id', sa.String(36), unique=True, index=True),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
    )
    
    # Create location_updates table
    op.create_table(
        'location_updates',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('postman_id', sa.String(36), sa.ForeignKey('postmen.id'), nullable=False, index=True),
        sa.Column('lat', sa.Float, nullable=False),
        sa.Column('lng', sa.Float, nullable=False),
        sa.Column('accuracy', sa.Float),
        sa.Column('altitude', sa.Float),
        sa.Column('speed', sa.Float),
        sa.Column('heading', sa.Float),
        sa.Column('battery_level', sa.Integer),
        sa.Column('is_charging', sa.Boolean),
        sa.Column('client_timestamp', sa.DateTime, nullable=False),
        sa.Column('server_timestamp', sa.DateTime, server_default=sa.func.now()),
        sa.Column('active_parcel_id', sa.String(36)),
    )
    
    # Create composite index for location queries
    op.create_index(
        'idx_location_postman_time',
        'location_updates',
        ['postman_id', 'server_timestamp']
    )
    
    # Create proof_of_delivery table
    op.create_table(
        'proof_of_delivery',
        sa.Column('id', sa.String(36), primary_key=True),
        sa.Column('parcel_id', sa.String(36), sa.ForeignKey('parcels.id'), nullable=False, unique=True, index=True),
        sa.Column('otp_verified', sa.Boolean, default=False),
        sa.Column('otp_code', sa.String(6)),
        sa.Column('otp_verified_at', sa.DateTime),
        sa.Column('has_photo', sa.Boolean, default=False),
        sa.Column('photo_path', sa.String(255)),
        sa.Column('photo_captured_at', sa.DateTime),
        sa.Column('has_signature', sa.Boolean, default=False),
        sa.Column('signature_path', sa.String(255)),
        sa.Column('received_by_name', sa.String(100)),
        sa.Column('received_by_relation', sa.String(50)),
        sa.Column('delivery_notes', sa.Text),
        sa.Column('created_at', sa.DateTime, server_default=sa.func.now()),
        sa.Column('updated_at', sa.DateTime, server_default=sa.func.now(), onupdate=sa.func.now()),
    )


def downgrade() -> None:
    op.drop_table('proof_of_delivery')
    op.drop_index('idx_location_postman_time', 'location_updates')
    op.drop_table('location_updates')
    op.drop_table('delivery_status_history')
    op.drop_table('parcels')
    op.drop_table('postmen')
