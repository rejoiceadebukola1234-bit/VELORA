
"""
Velora Database Schema

Defines the database structure used to store and
search documents.
"""

import sqlite3


def create_schema(connection: sqlite3.Connection) -> None:
    """
    Create the initial Velora database tables,
    indexes and full-text search triggers.
    """

    connection.executescript(
        """
        -- ==========================================
        -- DOCUMENTS TABLE
        -- ==========================================

        CREATE TABLE IF NOT EXISTS documents (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            url TEXT NOT NULL UNIQUE,

            title TEXT NOT NULL DEFAULT '',

            content TEXT NOT NULL DEFAULT '',

            description TEXT NOT NULL DEFAULT '',

            source_type TEXT NOT NULL DEFAULT 'web',

            language TEXT NOT NULL DEFAULT 'unknown',

            content_hash TEXT,

            metadata_json TEXT NOT NULL DEFAULT '{}',

            status TEXT NOT NULL DEFAULT 'active'
                CHECK (status IN ('active', 'archived')),

            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,

            indexed_at TEXT
        );


        -- ==========================================
        -- DATABASE INDEXES
        -- ==========================================

        CREATE INDEX IF NOT EXISTS idx_documents_status
        ON documents(status);

        CREATE INDEX IF NOT EXISTS idx_documents_source_type
        ON documents(source_type);

        CREATE INDEX IF NOT EXISTS idx_documents_created_at
        ON documents(created_at);


        -- ==========================================
        -- FULL-TEXT SEARCH TABLE
        -- ==========================================

        CREATE VIRTUAL TABLE IF NOT EXISTS documents_fts
        USING fts5(
            title,
            content,
            content='documents',
            content_rowid='id',
            tokenize='unicode61'
        );


        -- ==========================================
        -- AUTOMATIC SEARCH INDEX UPDATES
        -- ==========================================

        CREATE TRIGGER IF NOT EXISTS documents_after_insert
        AFTER INSERT ON documents
        BEGIN
            INSERT INTO documents_fts(rowid, title, content)
            VALUES (new.id, new.title, new.content);
        END;


        CREATE TRIGGER IF NOT EXISTS documents_after_delete
        AFTER DELETE ON documents
        BEGIN
            INSERT INTO documents_fts(
                documents_fts,
                rowid,
                title,
                content
            )
            VALUES (
                'delete',
                old.id,
                old.title,
                old.content
            );
        END;


        CREATE TRIGGER IF NOT EXISTS documents_after_update
        AFTER UPDATE ON documents
        BEGIN
            INSERT INTO documents_fts(
                documents_fts,
                rowid,
                title,
                content
            )
            VALUES (
                'delete',
                old.id,
                old.title,
                old.content
            );

            INSERT INTO documents_fts(rowid, title, content)
            VALUES (new.id, new.title, new.content);
        END;
        """
    )

    connection.commit()
