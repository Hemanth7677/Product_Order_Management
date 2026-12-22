"""Product-owned reservation ledger."""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = '0002_reservations'
down_revision = '0001_products'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        'reservations',
        sa.Column('order_id', sa.Uuid(), primary_key=True),
        sa.Column('request_items', postgresql.JSONB(none_as_null=True), nullable=True),
        sa.Column('status', sa.String(16), nullable=False),
        sa.Column('error_code', sa.Integer(), nullable=True),
        sa.Column('error_detail', sa.String(250), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("status IN ('processing', 'reserved', 'rejected', 'released')", name='ck_reservation_status'),
    )
    op.create_table(
        'reservation_items',
        sa.Column('order_id', sa.Uuid(), sa.ForeignKey('reservations.order_id', ondelete='RESTRICT'), primary_key=True),
        sa.Column('product_id', sa.Integer(), sa.ForeignKey('products.id', ondelete='RESTRICT'), primary_key=True),
        sa.Column('product_name', sa.String(100), nullable=False),
        sa.Column('unit_price', sa.Numeric(8, 2), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('line_total', sa.Numeric(12, 2), nullable=False),
        sa.CheckConstraint('quantity > 0', name='ck_reservation_quantity_positive'),
        sa.CheckConstraint('unit_price > 0', name='ck_reservation_price_positive'),
        sa.CheckConstraint('line_total = unit_price * quantity', name='ck_reservation_line_total'),
    )


def downgrade():
    op.drop_table('reservation_items')
    op.drop_table('reservations')
