-- Employee Table Schema
CREATE TABLE IF NOT EXISTS employee (
    empid SERIAL PRIMARY KEY,
    empname VARCHAR(100) NOT NULL,
    empsal NUMERIC(10, 2) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Function to notify on employee insert
CREATE OR REPLACE FUNCTION notify_employee_insert()
RETURNS TRIGGER AS $$
DECLARE
    payload JSON;
BEGIN
    -- Build JSON payload with the new employee data
    payload = json_build_object(
        'empid', NEW.empid,
        'empname', NEW.empname,
        'empsal', NEW.empsal,
        'created_at', NEW.created_at
    );
    
    -- Send notification on employee_channel
    PERFORM pg_notify('employee_channel', payload::text);
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Create trigger for INSERT operations
DROP TRIGGER IF EXISTS employee_insert_trigger ON employee;
CREATE TRIGGER employee_insert_trigger
    AFTER INSERT ON employee
    FOR EACH ROW
    EXECUTE FUNCTION notify_employee_insert();

-- Insert sample data for testing
INSERT INTO employee (empname, empsal) VALUES 
    ('Alice Johnson', 85000.00),
    ('Bob Smith', 72000.00),
    ('Carol Williams', 95000.00);

-- Verify the setup
SELECT * FROM employee;
