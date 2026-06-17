"""initial schema

Revision ID: 0001_initial
Revises:
Create Date: 2026-06-16

This migration creates the full initial schema for the marketplace.
Generated to match app/models/models.py exactly.
"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0001_initial'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # ─── user ──────────────────────────────────────────────────────────────
    op.create_table(
        'user',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('email', sa.String(255), nullable=False),
        sa.Column('password_hash', sa.String(255), nullable=False),
        sa.Column('phone', sa.String(20), nullable=True),
        sa.Column('full_name', sa.String(255), nullable=False),
        sa.Column('role', sa.Enum('buyer', 'seller', 'moderator', 'superadmin', name='userrole'), nullable=False, server_default='buyer'),
        sa.Column('referral_code', sa.String(32), nullable=True),
        sa.Column('balance', sa.Numeric(12, 2), nullable=False, server_default='0.00'),
        sa.Column('bonus_balance', sa.Numeric(12, 2), nullable=False, server_default='0.00'),
        sa.Column('is_superuser', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('is_staff', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('referred_by_id', sa.BigInteger(), sa.ForeignKey('user.id'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('email'),
        sa.UniqueConstraint('referral_code'),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_user_email', 'user', ['email'])
    op.create_index('ix_user_referral_code', 'user', ['referral_code'])
    op.create_index('ix_user_role', 'user', ['role'])
    op.create_index('ix_user_is_active', 'user', ['is_active'])

    # ─── shop ──────────────────────────────────────────────────────────────
    op.create_table(
        'shop',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('owner_id', sa.BigInteger(), sa.ForeignKey('user.id'), nullable=False),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('logo_url', sa.String(512), nullable=True),
        sa.Column('commission_percent', sa.Numeric(5, 2), nullable=True),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('rating', sa.Numeric(3, 2), nullable=False, server_default='0.00'),
        sa.Column('total_sales', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('owner_id'),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_shop_is_active', 'shop', ['is_active'])

    # ─── category ──────────────────────────────────────────────────────────
    op.create_table(
        'category',
        sa.Column('id', sa.Integer(), autoincrement=True, primary_key=True),
        sa.Column('parent_id', sa.Integer(), sa.ForeignKey('category.id'), nullable=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('slug', sa.String(255), nullable=False),
        sa.Column('image', sa.String(512), nullable=True),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0'),
        sa.UniqueConstraint('slug'),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_category_slug', 'category', ['slug'])

    # ─── product ───────────────────────────────────────────────────────────
    op.create_table(
        'product',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('shop_id', sa.BigInteger(), sa.ForeignKey('shop.id'), nullable=False),
        sa.Column('category_id', sa.Integer(), sa.ForeignKey('category.id'), nullable=False),
        sa.Column('title', sa.String(512), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('price', sa.Numeric(12, 2), nullable=False),
        sa.Column('compare_at_price', sa.Numeric(12, 2), nullable=True),
        sa.Column('quantity', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('weight_g', sa.Integer(), nullable=False, server_default='500'),
        sa.Column('status', sa.Enum('pending', 'active', 'rejected', 'blocked', name='productstatus'), nullable=False, server_default='pending'),
        sa.Column('moderation_reason', sa.Text(), nullable=True),
        sa.Column('rating', sa.Numeric(3, 2), nullable=False, server_default='0.00'),
        sa.Column('reviews_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('views_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_product_shop_id', 'product', ['shop_id'])
    op.create_index('ix_product_category_id', 'product', ['category_id'])
    op.create_index('ix_product_status', 'product', ['status'])
    op.create_index('ix_product_price', 'product', ['price'])
    op.create_index('ix_product_rating', 'product', ['rating'])
    op.create_index('ix_product_title', 'product', ['title'])

    # ─── product_image ─────────────────────────────────────────────────────
    op.create_table(
        'product_image',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('product_id', sa.BigInteger(), sa.ForeignKey('product.id'), nullable=False),
        sa.Column('url', sa.String(512), nullable=False),
        sa.Column('is_main', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('sort_order', sa.Integer(), nullable=False, server_default='0'),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_product_image_product_id', 'product_image', ['product_id'])

    # ─── cart_item ─────────────────────────────────────────────────────────
    op.create_table(
        'cart_item',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('user.id'), nullable=False),
        sa.Column('product_id', sa.BigInteger(), sa.ForeignKey('product.id'), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('user_id', 'product_id', name='uq_cart_user_product'),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_cart_item_user_id', 'cart_item', ['user_id'])

    # ─── coupon ────────────────────────────────────────────────────────────
    op.create_table(
        'coupon',
        sa.Column('id', sa.Integer(), autoincrement=True, primary_key=True),
        sa.Column('code', sa.String(50), nullable=False),
        sa.Column('discount_type', sa.Enum('percent', 'fixed', name='discounttype'), nullable=False),
        sa.Column('discount_value', sa.Numeric(10, 2), nullable=False),
        sa.Column('valid_from', sa.DateTime(timezone=True), nullable=False),
        sa.Column('valid_until', sa.DateTime(timezone=True), nullable=False),
        sa.Column('max_uses', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('used_count', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('min_order_amount', sa.Numeric(12, 2), nullable=False, server_default='0.00'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('code'),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_coupon_code', 'coupon', ['code'])

    # ─── order ─────────────────────────────────────────────────────────────
    op.create_table(
        'order',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('buyer_id', sa.BigInteger(), sa.ForeignKey('user.id'), nullable=False),
        sa.Column('total_price', sa.Numeric(12, 2), nullable=False),
        sa.Column('subtotal', sa.Numeric(12, 2), nullable=False),
        sa.Column('delivery_cost', sa.Numeric(12, 2), nullable=False, server_default='0.00'),
        sa.Column('platform_fee', sa.Numeric(12, 2), nullable=False, server_default='0.00'),
        sa.Column('seller_net', sa.Numeric(12, 2), nullable=False, server_default='0.00'),
        sa.Column('commission_percent_used', sa.Numeric(5, 2), nullable=False, server_default='10.00'),
        sa.Column('bonus_used', sa.Numeric(12, 2), nullable=False, server_default='0.00'),
        sa.Column('status', sa.Enum(
            'pending_payment', 'paid', 'processing', 'shipped',
            'delivered', 'completed', 'cancelled', 'refunded',
            name='orderstatus'), nullable=False, server_default='pending_payment'),
        sa.Column('delivery_address', sa.Text(), nullable=False),
        sa.Column('coupon_id', sa.Integer(), sa.ForeignKey('coupon.id'), nullable=True),
        sa.Column('coupon_discount', sa.Numeric(12, 2), nullable=False, server_default='0.00'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_order_buyer_id', 'order', ['buyer_id'])
    op.create_index('ix_order_status', 'order', ['status'])
    op.create_index('ix_order_created_at', 'order', ['created_at'])

    # ─── order_item ────────────────────────────────────────────────────────
    op.create_table(
        'order_item',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('order_id', sa.BigInteger(), sa.ForeignKey('order.id'), nullable=False),
        sa.Column('product_id', sa.BigInteger(), sa.ForeignKey('product.id'), nullable=False),
        sa.Column('quantity', sa.Integer(), nullable=False),
        sa.Column('price_at_time', sa.Numeric(12, 2), nullable=False),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_order_item_order_id', 'order_item', ['order_id'])

    # ─── payment ───────────────────────────────────────────────────────────
    op.create_table(
        'payment',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('order_id', sa.BigInteger(), sa.ForeignKey('order.id'), nullable=False),
        sa.Column('gateway', sa.Enum('yookassa', 'cloudpayments', name='paymentgateway'), nullable=False),
        sa.Column('gateway_payment_id', sa.String(255), nullable=True),
        sa.Column('amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('status', sa.Enum('pending', 'succeeded', 'cancelled', 'refunded', name='paymentstatus'), nullable=False, server_default='pending'),
        sa.Column('confirmation_url', sa.String(1024), nullable=True),
        sa.Column('paid_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('order_id'),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_payment_gateway_payment_id', 'payment', ['gateway_payment_id'])

    # ─── transaction ───────────────────────────────────────────────────────
    op.create_table(
        'transaction',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('user.id'), nullable=False),
        sa.Column('type', sa.Enum(
            'order_payment', 'order_refund', 'commission', 'payout', 'referral_reward', 'bonus_used',
            name='transactiontype'), nullable=False),
        sa.Column('amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('order_id', sa.BigInteger(), sa.ForeignKey('order.id'), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('balance_after', sa.Numeric(12, 2), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_transaction_user_id', 'transaction', ['user_id'])
    op.create_index('ix_transaction_type', 'transaction', ['type'])

    # ─── delivery_info ─────────────────────────────────────────────────────
    op.create_table(
        'delivery_info',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('order_id', sa.BigInteger(), sa.ForeignKey('order.id'), nullable=False),
        sa.Column('delivery_service', sa.String(50), nullable=False, server_default='cdek'),
        sa.Column('tracking_number', sa.String(100), nullable=True),
        sa.Column('cost', sa.Numeric(12, 2), nullable=False),
        sa.Column('estimated_days', sa.Integer(), nullable=False, server_default='5'),
        sa.Column('city_from', sa.String(255), nullable=False, server_default='Москва'),
        sa.Column('city_to', sa.String(255), nullable=False),
        sa.Column('address', sa.Text(), nullable=False),
        sa.Column('shipped_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('delivered_at', sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint('order_id'),
        mysql_engine='InnoDB',
    )

    # ─── referral ──────────────────────────────────────────────────────────
    op.create_table(
        'referral',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('referrer_id', sa.BigInteger(), sa.ForeignKey('user.id'), nullable=False),
        sa.Column('referred_user_id', sa.BigInteger(), sa.ForeignKey('user.id'), nullable=False),
        sa.Column('type', sa.Enum('buyer', 'seller', name='referraltype'), nullable=False),
        sa.Column('code', sa.String(32), nullable=False),
        sa.Column('reward_paid', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('referred_user_id'),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_referral_referrer_id', 'referral', ['referrer_id'])

    # ─── referral_reward ───────────────────────────────────────────────────
    op.create_table(
        'referral_reward',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('referral_id', sa.BigInteger(), sa.ForeignKey('referral.id'), nullable=False),
        sa.Column('amount', sa.Numeric(12, 2), nullable=False),
        sa.Column('type', sa.Enum('buyer', 'seller', name='referraltype_reward'), nullable=False),
        sa.Column('status', sa.String(20), nullable=False, server_default='pending'),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        mysql_engine='InnoDB',
    )

    # ─── balance_transaction ───────────────────────────────────────────────
    op.create_table(
        'balance_transaction',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('user.id'), nullable=False),
        sa.Column('change', sa.Numeric(12, 2), nullable=False),
        sa.Column('type', sa.Enum('credit', 'debit', name='balancetransactiontype'), nullable=False),
        sa.Column('reference_type', sa.String(50), nullable=True),
        sa.Column('reference_id', sa.BigInteger(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('balance_after', sa.Numeric(12, 2), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_balance_tx_user_id', 'balance_transaction', ['user_id'])

    # ─── report ────────────────────────────────────────────────────────────
    op.create_table(
        'report',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('reporter_id', sa.BigInteger(), sa.ForeignKey('user.id'), nullable=False),
        sa.Column('target_type', sa.String(20), nullable=False),
        sa.Column('target_id', sa.BigInteger(), nullable=False),
        sa.Column('reason', sa.Text(), nullable=False),
        sa.Column('status', sa.Enum('open', 'in_review', 'resolved', 'dismissed', name='reportstatus'), nullable=False, server_default='open'),
        sa.Column('moderator_id', sa.BigInteger(), sa.ForeignKey('user.id'), nullable=True),
        sa.Column('resolution', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_report_status', 'report', ['status'])
    op.create_index('ix_report_target', 'report', ['target_type', 'target_id'])

    # ─── review ────────────────────────────────────────────────────────────
    op.create_table(
        'review',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('user.id'), nullable=False),
        sa.Column('product_id', sa.BigInteger(), sa.ForeignKey('product.id'), nullable=False),
        sa.Column('rating', sa.Integer(), nullable=False),
        sa.Column('text', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('user_id', 'product_id', name='uq_review_user_product'),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_review_product_id', 'review', ['product_id'])

    # ─── favorite ──────────────────────────────────────────────────────────
    op.create_table(
        'favorite',
        sa.Column('id', sa.BigInteger(), autoincrement=True, primary_key=True),
        sa.Column('user_id', sa.BigInteger(), sa.ForeignKey('user.id'), nullable=False),
        sa.Column('product_id', sa.BigInteger(), sa.ForeignKey('product.id'), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint('user_id', 'product_id', name='uq_favorite_user_product'),
        mysql_engine='InnoDB',
    )
    op.create_index('ix_favorite_user_id', 'favorite', ['user_id'])

    # ─── settings ──────────────────────────────────────────────────────────
    op.create_table(
        'settings',
        sa.Column('key', sa.String(100), primary_key=True),
        sa.Column('value', sa.Text(), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('updated_at', sa.DateTime(timezone=True), nullable=False),
        mysql_engine='InnoDB',
    )


def downgrade() -> None:
    op.drop_table('settings')
    op.drop_table('favorite')
    op.drop_table('review')
    op.drop_table('report')
    op.drop_table('balance_transaction')
    op.drop_table('referral_reward')
    op.drop_table('referral')
    op.drop_table('delivery_info')
    op.drop_table('transaction')
    op.drop_table('payment')
    op.drop_table('order_item')
    op.drop_table('order')
    op.drop_table('coupon')
    op.drop_table('cart_item')
    op.drop_table('product_image')
    op.drop_table('product')
    op.drop_table('category')
    op.drop_table('shop')
    op.drop_table('user')
