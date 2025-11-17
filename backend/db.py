"""
Database Module
Handles PostgreSQL database operations for storing predictions
"""

import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import datetime
from typing import Dict, Any, Optional
from backend.config_loader import config
import json


class Database:
    """Database handler for storing prediction requests and responses"""
    
    def __init__(self):
        """Initialize database connection"""
        self.db_config = config.get_database_config()
        self.connection = None
        self.cursor = None
    
    def connect(self):
        """Establish database connection"""
        try:
            self.connection = psycopg2.connect(
                host=self.db_config.get('host'),
                port=self.db_config.get('port'),
                database=self.db_config.get('database'),
                user=self.db_config.get('user'),
                password=self.db_config.get('password')
            )
            self.cursor = self.connection.cursor(cursor_factory=RealDictCursor)
            print("✓ Database connected successfully")
        except psycopg2.Error as e:
            print(f"✗ Database connection failed: {e}")
            raise
    
    def disconnect(self):
        """Close database connection"""
        if self.cursor:
            self.cursor.close()
        if self.connection:
            self.connection.close()
        print("✓ Database connection closed")
    
    def create_table(self):
        """Create predictions table if not exists"""
        create_table_query = """
        CREATE TABLE IF NOT EXISTS predictions (
            id SERIAL PRIMARY KEY,
            timestamp TIMESTAMP NOT NULL,
            row_id INTEGER,
            input_features JSONB NOT NULL,
            prediction_result JSONB NOT NULL,
            api_key VARCHAR(255) NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
        """
        
        try:
            self.cursor.execute(create_table_query)
            self.connection.commit()
            print("✓ Predictions table created/verified")
        except psycopg2.Error as e:
            print(f"✗ Error creating table: {e}")
            self.connection.rollback()
            raise
    
    def insert_prediction(
        self,
        row_id: Optional[int],
        input_features: Dict[str, Any],
        prediction_result: Dict[str, Any],
        api_key: str
    ) -> int:
        """
        Insert prediction record into database
        
        Args:
            row_id: Row ID from test data
            input_features: Input features used for prediction
            prediction_result: Prediction results
            api_key: API key used for authentication
            
        Returns:
            ID of inserted record
        """
        insert_query = """
        INSERT INTO predictions (timestamp, row_id, input_features, prediction_result, api_key)
        VALUES (%s, %s, %s, %s, %s)
        RETURNING id;
        """
        
        try:
            self.cursor.execute(
                insert_query,
                (
                    datetime.now(),
                    row_id,
                    json.dumps(input_features),
                    json.dumps(prediction_result),
                    api_key
                )
            )
            self.connection.commit()
            record_id = self.cursor.fetchone()['id']
            return record_id
        except psycopg2.Error as e:
            print(f"✗ Error inserting prediction: {e}")
            self.connection.rollback()
            raise
    
    def get_all_predictions(self, limit: int = 100):
        """
        Retrieve all predictions from database
        
        Args:
            limit: Maximum number of records to retrieve
            
        Returns:
            List of prediction records
        """
        query = "SELECT * FROM predictions ORDER BY created_at DESC LIMIT %s;"
        
        try:
            self.cursor.execute(query, (limit,))
            return self.cursor.fetchall()
        except psycopg2.Error as e:
            print(f"✗ Error fetching predictions: {e}")
            raise
    
    def get_prediction_by_id(self, prediction_id: int):
        """
        Retrieve specific prediction by ID
        
        Args:
            prediction_id: ID of prediction record
            
        Returns:
            Prediction record or None
        """
        query = "SELECT * FROM predictions WHERE id = %s;"
        
        try:
            self.cursor.execute(query, (prediction_id,))
            return self.cursor.fetchone()
        except psycopg2.Error as e:
            print(f"✗ Error fetching prediction: {e}")
            raise


# Global database instance
db = Database()
