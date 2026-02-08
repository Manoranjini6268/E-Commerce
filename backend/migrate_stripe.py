"""
Database Migration: Add Stripe Payment Intent ID to Orders
Run this script to add the stripe_payment_intent_id column to existing orders table
"""
import pymysql
import sys
from getpass import getpass


def migrate_database():
    print("=" * 60)
    print("Database Migration: Add Stripe Payment Support")
    print("=" * 60)
    
    # Get MySQL credentials
    print("\nEnter your MySQL credentials:")
    mysql_user = input("MySQL Username (default: root): ").strip() or "root"
    mysql_password = getpass("MySQL Password: ")
    mysql_host = input("MySQL Host (default: localhost): ").strip() or "localhost"
    mysql_port = input("MySQL Port (default: 3306): ").strip() or "3306"
    
    try:
        # Connect to MySQL database
        print("\nConnecting to MySQL...")
        connection = pymysql.connect(
            host=mysql_host,
            port=int(mysql_port),
            user=mysql_user,
            password=mysql_password,
            database='ecommerce_db'
        )
        
        cursor = connection.cursor()
        
        # Check if column already exists
        cursor.execute("""
            SELECT COUNT(*) 
            FROM information_schema.COLUMNS 
            WHERE TABLE_SCHEMA = 'ecommerce_db' 
            AND TABLE_NAME = 'orders' 
            AND COLUMN_NAME = 'stripe_payment_intent_id'
        """)
        
        exists = cursor.fetchone()[0]
        
        if exists:
            print("✓ Column 'stripe_payment_intent_id' already exists in orders table")
        else:
            # Add stripe_payment_intent_id column
            print("Adding 'stripe_payment_intent_id' column to orders table...")
            cursor.execute("""
                ALTER TABLE orders 
                ADD COLUMN stripe_payment_intent_id VARCHAR(255) DEFAULT NULL
            """)
            connection.commit()
            print("✓ Column added successfully!")
        
        cursor.close()
        connection.close()
        
        print("\n" + "=" * 60)
        print("✓ Migration completed successfully!")
        print("=" * 60)
        print("\nYou can now use Stripe payment integration.")
        print("Restart your Flask server if it's running.")
        
        return True
        
    except pymysql.Error as e:
        print(f"\n✗ MySQL Error: {e}")
        print("\nPlease check your credentials and database name.")
        return False
    except Exception as e:
        print(f"\n✗ Error: {e}")
        return False


if __name__ == "__main__":
    success = migrate_database()
    sys.exit(0 if success else 1)
