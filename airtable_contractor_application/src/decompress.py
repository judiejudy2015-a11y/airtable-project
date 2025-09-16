import json
import sys
from airtable_utils import get_table, find_by_field, create_record, fetch_all_records, update_record

def decompress_and_upsert(applicant_id):
    """Main decompression function matching your exact JSON structure"""
    try:
        # First verify the applicant exists
        applicants = find_by_field('applicants', 'Applicant ID', applicant_id)
        if not applicants:
            raise ValueError(f"No applicant found with ID: {applicant_id}")
        
        # Get the compressed JSON payload
        compressed_json = applicants[0]['fields'].get('Compressed JSON')
        if not compressed_json:
            raise ValueError(f"No compressed JSON found for applicant {applicant_id}")
        
        try:
            payload = json.loads(compressed_json)
        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in Compressed JSON field: {str(e)}")

        # Upsert Personal Details (with exact field names from JSON)
        upsert_personal_details(applicant_id, payload.get('personal', {}))
        
        # Refresh Work Experiences
        refresh_work_experiences(applicant_id, payload.get('experience', []))
        
        # Upsert Salary Preferences
        upsert_salary_preferences(applicant_id, payload.get('salary', {}))
        
        print(f"Successfully decompressed records for applicant {applicant_id}")
        return True

    except Exception as e:
        print(f"Error processing applicant {applicant_id}: {str(e)}", file=sys.stderr)
        return False

def upsert_personal_details(applicant_id, personal_data):
    """Update or create personal details with exact field names"""
    existing = find_by_field('personal', 'Applicant ID', applicant_id)
    fields = {
        'Full name': personal_data.get('Full name', ''),  # Note: 'Full name' not 'Full Name'
        'Email': personal_data.get('Email', ''),
        'Location': personal_data.get('Location', ''),
        'LinkedIn': personal_data.get('LinkedIn', '')
    }
    
    if existing:
        update_record('personal', existing[0]['id'], fields)
    else:
        fields['Applicant ID'] = [applicant_id]  # Array format for linked records
        create_record('personal', fields)

def refresh_work_experiences(applicant_id, experiences):
    """Special handling for Work Experience"""
    work_table = get_table('work')
    
    # Delete existing records
    existing_work = fetch_all_records('work')
    to_delete = [
        w['id'] for w in existing_work
        if w['fields'].get('Applicant ID') and applicant_id in w['fields']['Applicant ID']
    ]
    for record_id in to_delete:
        work_table.delete(record_id)
    
    # Create new records with exact field names
    for exp in experiences:
        create_record('work', {
            'Applicant ID': [applicant_id],
            'Company': exp.get('Company', ''),
            'Title': exp.get('Title', ''),
            'Start': exp.get('Start', ''),
            'End': exp.get('End', ''),
            'Technologies': exp.get('Technologies', '')
        })

def upsert_salary_preferences(applicant_id, salary_data):
    """Update or create salary preferences with exact field names"""
    existing = find_by_field('salary', 'Applicant ID', applicant_id)
    fields = {
        'Preferred Rate': float(salary_data.get('Preferred Rate', 0)),
        'Minimum Rate': float(salary_data.get('Minimum Rate', 0)),
        'Currency': salary_data.get('Currency', 'USD'),
        'Availability': salary_data.get('Availability', '0')  # Kept as string to match your JSON
    }
    
    if existing:
        update_record('salary', existing[0]['id'], fields)
    else:
        fields['Applicant ID'] = [applicant_id]
        create_record('salary', fields)

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("Usage: python decompress.py <applicant_id>")
        print("Example: python decompress.py recfkVfaRfodDrzKb")
        sys.exit(1)

    success = decompress_and_upsert(sys.argv[1])
    sys.exit(0 if success else 1)