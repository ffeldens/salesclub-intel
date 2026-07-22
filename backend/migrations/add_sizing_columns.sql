-- Migration: Add Market Sizing (TAM/SAM/SOM) support
-- Uses VARCHAR instead of ENUM for report_type to avoid SQLAlchemy enum mapping issues

-- 1. Drop old enum-based column if it exists
ALTER TABLE reports DROP COLUMN IF EXISTS report_type;
DROP TYPE IF EXISTS reporttypeenum;

-- 2. Add report_type as VARCHAR (simpler, no enum conflicts)
ALTER TABLE reports
ADD COLUMN IF NOT EXISTS report_type VARCHAR(20) DEFAULT 'intelligence';

-- 3. Add sizing_data column (JSONB for TAM/SAM/SOM data)
ALTER TABLE reports
ADD COLUMN IF NOT EXISTS sizing_data JSONB;

-- Verify
SELECT column_name, data_type
FROM information_schema.columns
WHERE table_name = 'reports'
AND column_name IN ('report_type', 'sizing_data');
