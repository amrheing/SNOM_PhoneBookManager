#!/usr/bin/env python3
"""
Phone Book Web GUI Application
Simple web interface for managing XML phone book
"""

from flask import Flask, render_template, request, jsonify, send_file
import re
import csv
import html
import os
import xml.etree.ElementTree as ET
from xml.dom import minidom
import tempfile
import json

app = Flask(__name__)

class PhoneBookManager:
    def __init__(self, xml_file):
        self.xml_file = xml_file
        self.contacts = []
        self.next_index = 0
        self.load_contacts()
    
    def load_contacts(self):
        """Load contacts from XML file using regex parsing"""
        try:
            if not os.path.exists(self.xml_file):
                return
                
            with open(self.xml_file, 'r', encoding='utf-8') as f:
                content = f.read()
            
            # Find all item blocks using regex
            item_pattern = r'<item[^>]*>(.*?)</item>'
            item_matches = re.finditer(item_pattern, content, re.DOTALL)
            
            self.contacts = []
            max_index = 0
            
            for match in item_matches:
                full_match = match.group(0)
                item_content = match.group(1)
                
                contact = {}
                
                # Extract attributes from item tag
                if 'index=' in full_match:
                    index_match = re.search(r'index="([^"]*)"', full_match)
                    contact['index'] = index_match.group(1) if index_match else ''
                    try:
                        idx_val = int(contact['index'])
                        max_index = max(max_index, idx_val)
                    except:
                        pass
                        
                if 'context=' in full_match:
                    context_match = re.search(r'context="([^"]*)"', full_match)
                    contact['context'] = context_match.group(1) if context_match else ''
                    
                if 'type=' in full_match:
                    type_match = re.search(r'type="([^"]*)"', full_match)
                    contact['type'] = type_match.group(1) if type_match else ''
                    
                if 'fav=' in full_match:
                    fav_match = re.search(r'fav="([^"]*)"', full_match)
                    contact['fav'] = fav_match.group(1) if fav_match else 'false'
                    
                if 'mod=' in full_match:
                    mod_match = re.search(r'mod="([^"]*)"', full_match)
                    contact['mod'] = mod_match.group(1) if mod_match else 'true'
                
                # Extract elements
                element_tags = ['name', 'number', 'number_type', 'first_name', 'last_name', 'organization', 'group']
                
                for tag in element_tags:
                    pattern = rf'<{tag}>([^<]*)</{tag}>'
                    match_elem = re.search(pattern, item_content)
                    contact[tag] = html.unescape(match_elem.group(1)) if match_elem else ''
                
                self.contacts.append(contact)
            
            self.next_index = max_index + 1
            
        except Exception as e:
            print(f"Error loading contacts: {e}")
    
    def add_contact(self, contact_data):
        """Add a new contact"""
        contact = contact_data.copy()
        contact['index'] = str(self.next_index)
        contact['fav'] = 'false'
        contact['mod'] = 'true'
        
        # Auto-generate name if not provided
        if not contact.get('name') and contact.get('first_name') and contact.get('last_name'):
            contact['name'] = f"{contact['last_name']}, {contact['first_name']}"
            if contact.get('number_type'):
                contact['name'] += f" - {contact['number_type']}"
        
        self.next_index += 1
        self.contacts.append(contact)
        # Don't auto-save, let user manually save changes
        return True
    
    def update_contact(self, index, contact_data):
        """Update an existing contact"""
        if 0 <= index < len(self.contacts):
            contact = contact_data.copy()
            contact['index'] = self.contacts[index]['index']
            contact['mod'] = 'true'
            
            # Auto-generate name if not provided
            if not contact.get('name') and contact.get('first_name') and contact.get('last_name'):
                contact['name'] = f"{contact['last_name']}, {contact['first_name']}"
                if contact.get('number_type'):
                    contact['name'] += f" - {contact['number_type']}"
            
            self.contacts[index] = contact
            # Don't auto-save, let user manually save changes
            return True
        return False
    
    def duplicate_contact(self, index):
        """Duplicate a contact, inserting the copy after the original"""
        if 0 <= index < len(self.contacts):
            import copy
            duplicate = copy.deepcopy(self.contacts[index])
            duplicate['index'] = str(self.next_index)
            self.next_index += 1
            self.contacts.insert(index + 1, duplicate)
            return True
        return False

    def delete_contact(self, index):
        """Delete a contact"""
        if 0 <= index < len(self.contacts):
            del self.contacts[index]
            # Don't auto-save, let user manually save changes
            return True
        return False
    
    def save_xml(self):
        """Save contacts back to XML file"""
        try:
            # Create backup before saving
            if os.path.exists(self.xml_file):
                backup_file = self.xml_file.replace('.xml', '_backup.xml')
                with open(self.xml_file, 'r', encoding='utf-8') as original:
                    with open(backup_file, 'w', encoding='utf-8') as backup:
                        backup.write(original.read())
            
            # Create root element
            root = ET.Element("tbook")
            root.set("e", "2")
            
            # Add contacts in sorted order by index
            sorted_contacts = sorted(self.contacts, key=lambda x: int(x.get('index', '0')))
            
            for contact in sorted_contacts:
                item = ET.SubElement(root, "item")
                item.set("context", contact.get('context', ''))
                item.set("type", contact.get('type', ''))
                item.set("fav", contact.get('fav', 'false'))
                item.set("mod", contact.get('mod', 'true'))
                item.set("index", contact.get('index', ''))
                
                # Add sub-elements in specific order
                for tag in ['name', 'number', 'number_type', 'first_name', 'last_name', 'organization', 'group']:
                    if contact.get(tag):
                        elem = ET.SubElement(item, tag)
                        elem.text = str(contact[tag])
            
            # Create properly formatted XML with declaration
            tree = ET.ElementTree(root)
            
            # Write to file with proper XML declaration
            with open(self.xml_file, 'wb') as f:
                tree.write(f, encoding='utf-8', xml_declaration=True)
            
            print(f"Successfully saved {len(self.contacts)} contacts to {self.xml_file}")
            return True
            
        except Exception as e:
            print(f"Error saving XML: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def export_to_csv(self):
        """Export contacts to CSV and return file path"""
        try:
            # Create temporary CSV file
            csv_file = tempfile.mktemp(suffix='.csv')
            
            with open(csv_file, 'w', newline='', encoding='utf-8') as csvfile:
                # Define headers (excluding mod, index, and fav)
                headers = [
                    'context', 'type',
                    'name', 'number', 'number_type', 
                    'first_name', 'last_name', 'organization', 'group'
                ]
                
                writer = csv.writer(csvfile, delimiter=',', quotechar='"', quoting=csv.QUOTE_ALL)
                
                # Write header row
                writer.writerow(headers)
                
                # Write contact data
                for contact in self.contacts:
                    row = []
                    for header in headers:
                        value = contact.get(header, '')
                        # Set default context to 'line1' if empty
                        if header == 'context' and not value:
                            value = 'line1'
                        # Append " - <number_type>" postfix to name
                        if header == 'name' and contact.get('number_type'):
                            value = f"{value} - {contact['number_type']}"
                        row.append(value)
                    writer.writerow(row)
            
            return csv_file
            
        except Exception as e:
            print(f"Error exporting CSV: {e}")
            return None

# Initialize phone book manager
xml_path = "telefonbuch.xml"
phone_book = PhoneBookManager(xml_path)

if os.path.exists(xml_path) and phone_book.contacts:
    print(f"✅ Automatically loaded {len(phone_book.contacts)} contacts from {xml_path}")

@app.route('/')
def index():
    """Main page"""
    return render_template('index.html')

@app.route('/api/contacts')
def get_contacts():
    """Get all contacts from memory (don't reload from file)"""
    return jsonify(phone_book.contacts)

@app.route('/api/refresh')
def refresh_contacts():
    """Reload contacts from XML file"""
    phone_book.load_contacts()
    return jsonify({"success": True, "message": f"Reloaded {len(phone_book.contacts)} contacts from file"})

@app.route('/api/contacts', methods=['POST'])
def add_contact():
    """Add a new contact"""
    try:
        contact_data = request.get_json()
        if phone_book.add_contact(contact_data):
            return jsonify({"success": True, "message": "Contact added to memory"})
        else:
            return jsonify({"success": False, "message": "Failed to add contact"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/contacts/<int:index>', methods=['PUT'])
def update_contact(index):
    """Update a contact"""
    try:
        contact_data = request.get_json()
        if phone_book.update_contact(index, contact_data):
            return jsonify({"success": True, "message": "Contact updated in memory"})
        else:
            return jsonify({"success": False, "message": "Contact not found"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/contacts/<int:index>/duplicate', methods=['POST'])
def duplicate_contact(index):
    """Duplicate a contact"""
    try:
        if phone_book.duplicate_contact(index):
            return jsonify({"success": True, "message": "Contact duplicated"})
        else:
            return jsonify({"success": False, "message": "Contact not found"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/contacts/<int:index>', methods=['DELETE'])
def delete_contact(index):
    """Delete a contact"""
    try:
        if phone_book.delete_contact(index):
            return jsonify({"success": True, "message": "Contact deleted from memory"})
        else:
            return jsonify({"success": False, "message": "Contact not found"})
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/save')
def save_changes():
    """Save changes to XML file"""
    if phone_book.save_xml():
        return jsonify({"success": True, "message": "Changes saved successfully"})
    else:
        return jsonify({"success": False, "message": "Failed to save changes"})

@app.route('/api/export')
def export_csv():
    """Export contacts to CSV"""
    csv_file = phone_book.export_to_csv()
    if csv_file:
        return send_file(csv_file, 
                        as_attachment=True, 
                        download_name='telefonbuch.csv',
                        mimetype='text/csv')
    else:
        return jsonify({"success": False, "message": "Failed to export CSV"})

@app.route('/api/field-values/<field>')
def get_field_values(field):
    """Get unique values for a specific field"""
    try:
        if field not in ['group', 'context', 'number_type', 'organization']:
            return jsonify({"success": False, "message": "Invalid field"})
        
        # Get unique non-empty values for the field
        values = set()
        for contact in phone_book.contacts:
            value = contact.get(field, '').strip()
            if value:
                values.add(value)
        
        return jsonify({
            "success": True,
            "values": sorted(list(values))
        })
    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/find-replace', methods=['POST'])
def find_replace():
    """Perform find/replace operation on contacts"""
    try:
        data = request.get_json()
        find_pattern = data.get('find_pattern', '')
        replace_with = data.get('replace_with', '')
        column = data.get('column', 'name')
        use_regex = data.get('use_regex', False)
        case_sensitive = data.get('case_sensitive', False)
        scope = data.get('scope', 'all')
        selected_index = data.get('selected_index', -1)
        preview_only = data.get('preview_only', False)

        if not find_pattern:
            return jsonify({"success": False, "message": "Find pattern cannot be empty"})

        import re
        matches_count = 0
        contacts_affected = 0
        
        # Determine which contacts to process
        if scope == 'selected' and 0 <= selected_index < len(phone_book.contacts):
            contacts_to_process = [selected_index]
        elif scope == 'all':
            contacts_to_process = list(range(len(phone_book.contacts)))
        else:
            return jsonify({"success": False, "message": "Invalid scope or no contact selected"})

        # Process contacts
        for i in contacts_to_process:
            contact = phone_book.contacts[i]
            original_value = contact.get(column, '')
            
            if not original_value:
                continue
                
            try:
                if use_regex:
                    flags = 0 if case_sensitive else re.IGNORECASE
                    new_value = re.sub(find_pattern, replace_with, original_value, flags=flags)
                    current_matches = len(re.findall(find_pattern, original_value, flags=flags))
                else:
                    if case_sensitive:
                        current_matches = original_value.count(find_pattern)
                        new_value = original_value.replace(find_pattern, replace_with)
                    else:
                        # Case insensitive replacement for non-regex
                        pattern = re.escape(find_pattern)
                        new_value = re.sub(pattern, replace_with, original_value, flags=re.IGNORECASE)
                        current_matches = len(re.findall(pattern, original_value, flags=re.IGNORECASE))
                
                if new_value != original_value:
                    matches_count += current_matches
                    contacts_affected += 1
                    
                    if not preview_only:
                        phone_book.contacts[i][column] = new_value
                        
            except re.error as regex_error:
                return jsonify({"success": False, "message": f"Invalid regex pattern: {str(regex_error)}"})

        return jsonify({
            "success": True, 
            "message": f"Operation completed successfully",
            "matches_count": matches_count,
            "contacts_affected": contacts_affected
        })

    except Exception as e:
        return jsonify({"success": False, "message": str(e)})

@app.route('/api/load-xml', methods=['POST'])
def load_xml():
    """Load XML file from uploaded content"""
    try:
        if 'xmlContent' not in request.json:
            return jsonify({"success": False, "message": "No XML content provided"})
        
        xml_content = request.json['xmlContent']
        
        # Write content to temporary file
        temp_xml = tempfile.mktemp(suffix='.xml')
        with open(temp_xml, 'w', encoding='utf-8') as f:
            f.write(xml_content)
        
        # Create new phone book manager with the uploaded file
        global phone_book
        old_file = phone_book.xml_file
        phone_book = PhoneBookManager(temp_xml)
        
        # If loading was successful, copy to main file
        if phone_book.contacts:
            with open(old_file, 'w', encoding='utf-8') as f:
                f.write(xml_content)
            phone_book.xml_file = old_file
        
        # Clean up temp file
        if os.path.exists(temp_xml):
            os.remove(temp_xml)
            
        return jsonify({
            "success": True, 
            "message": f"Loaded {len(phone_book.contacts)} contacts from XML file"
        })
        
    except Exception as e:
        return jsonify({"success": False, "message": f"Error loading XML: {str(e)}"})

if __name__ == '__main__':
    # Create templates directory if it doesn't exist
    if not os.path.exists('templates'):
        os.makedirs('templates')
    
    # Create the HTML template
    html_template = '''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Phone Book Manager</title>
    <style>
        body {
            font-family: Arial, sans-serif;
            margin: 0;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
            background: white;
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px rgba(0,0,0,0.1);
        }
        h1 {
            color: #333;
            text-align: center;
            margin-bottom: 30px;
        }
        .controls {
            display: flex;
            gap: 10px;
            margin-bottom: 20px;
            flex-wrap: wrap;
        }
        button {
            padding: 10px 20px;
            border: none;
            border-radius: 4px;
            cursor: pointer;
            font-size: 14px;
        }
        .btn-primary { background-color: #007bff; color: white; }
        .btn-success { background-color: #28a745; color: white; }
        .btn-danger { background-color: #dc3545; color: white; }
        .btn-secondary { background-color: #6c757d; color: white; }
        button:hover { opacity: 0.8; }
        
        .search-box {
            padding: 8px;
            border: 1px solid #ddd;
            border-radius: 4px;
            margin-right: 10px;
            width: 200px;
        }
        
        table {
            width: 100%;
            border-collapse: collapse;
            margin-top: 10px;
        }
        th, td {
            padding: 8px 12px;
            text-align: left;
            border-bottom: 1px solid #ddd;
        }
        th {
            background-color: #f8f9fa;
            font-weight: bold;
            position: sticky;
            top: 0;
        }
        tr:hover {
            background-color: #f8f9fa;
        }
        tr.selected {
            background-color: #007bff !important;
            color: white;
        }
        
        .modal {
            display: none;
            position: fixed;
            z-index: 1000;
            left: 0;
            top: 0;
            width: 100%;
            height: 100%;
            background-color: rgba(0,0,0,0.5);
        }
        .modal-content {
            background-color: white;
            margin: 5% auto;
            padding: 20px;
            border-radius: 8px;
            width: 90%;
            max-width: 500px;
            max-height: 80vh;
            overflow-y: auto;
        }
        .form-group {
            margin-bottom: 15px;
        }
        label {
            display: block;
            margin-bottom: 5px;
            font-weight: bold;
        }
        input[type="text"], select {
            width: 100%;
            padding: 8px;
            border: 1px solid #ddd;
            border-radius: 4px;
            box-sizing: border-box;
        }
        select {
            cursor: pointer;
        }
        
        .status {
            margin-top: 10px;
            padding: 10px;
            border-radius: 4px;
            display: none;
        }
        .status.success {
            background-color: #d4edda;
            color: #155724;
            border: 1px solid #c3e6cb;
        }
        .status.error {
            background-color: #f8d7da;
            color: #721c24;
            border: 1px solid #f5c6cb;
        }
        
        .table-container {
            max-height: 500px;
            overflow-y: auto;
            border: 1px solid #ddd;
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>📱 Phone Book Manager</h1>
        
        <div class="controls">
            <input type="file" id="xmlFileInput" accept=".xml" style="display: none;" onchange="loadXMLFile(this)">
            <input type="text" id="searchBox" class="search-box" placeholder="Search contacts...">
            <button class="btn-secondary" onclick="document.getElementById('xmlFileInput').click()">Load XML</button>
            <button class="btn-primary" onclick="showAddModal()">Add Contact</button>
            <button class="btn-success" onclick="editContact()" id="editBtn" disabled>Edit Contact</button>
            <button class="btn-danger" onclick="deleteContact()" id="deleteBtn" disabled>Delete Contact</button>
            <button class="btn-primary" onclick="showFindReplaceModal()">Find/Replace</button>
            <button class="btn-secondary" onclick="refreshFromFile()">Refresh</button>
            <button class="btn-success" onclick="saveChanges()">Save Changes</button>
            <button class="btn-primary" onclick="exportCSV()">Export CSV</button>
        </div>
        
        <div class="table-container">
            <table id="contactsTable">
                <thead>
                    <tr>
                        <th>Index</th>
                        <th>Name</th>
                        <th>Number</th>
                        <th>Type</th>
                        <th>First Name</th>
                        <th>Last Name</th>
                        <th>Organization</th>
                        <th>Group</th>
                        <th>Context</th>
                    </tr>
                </thead>
                <tbody id="contactsBody">
                </tbody>
            </table>
        </div>
        
        <div class="status" id="statusDiv"></div>
    </div>

    <!-- Add/Edit Contact Modal -->
    <div id="contactModal" class="modal">
        <div class="modal-content">
            <h2 id="modalTitle">Add Contact</h2>
            <form id="contactForm">
                <div class="form-group">
                    <label for="name">Name:</label>
                    <input type="text" id="name" name="name">
                </div>
                <div class="form-group">
                    <label for="first_name">First Name:</label>
                    <input type="text" id="first_name" name="first_name">
                </div>
                <div class="form-group">
                    <label for="last_name">Last Name:</label>
                    <input type="text" id="last_name" name="last_name">
                </div>
                <div class="form-group">
                    <label for="number">Phone Number:</label>
                    <input type="text" id="number" name="number" required>
                </div>
                <div class="form-group">
                    <label for="number_type">Number Type:</label>
                    <select id="number_type" name="number_type">
                        <option value="">Select type...</option>
                        <option value="mobile">Mobile</option>
                        <option value="home">Home</option>
                        <option value="business">Business</option>
                        <option value="fax">Fax</option>
                    </select>
                </div>
                <div class="form-group">
                    <label for="organization">Organization:</label>
                    <input type="text" id="organization" name="organization">
                </div>
                <div class="form-group">
                    <label for="group">Group:</label>
                    <select id="group" name="group">
                        <option value="">Select group...</option>
                    </select>
                </div>
                <div class="form-group">
                    <label for="context">Context:</label>
                    <select id="context" name="context">
                        <option value="">Select context...</option>
                    </select>
                </div>
                <div class="form-group">
                    <label for="type">Type:</label>
                    <select id="type" name="type">
                        <option value="">Normal</option>
                        <option value="vip">VIP</option>
                    </select>
                </div>
                <div class="form-group">
                    <button type="submit" class="btn-success">Save</button>
                    <button type="button" class="btn-secondary" onclick="hideModal()">Cancel</button>
                </div>
            </form>
        </div>
    </div>

    <!-- Find/Replace Modal -->
    <div id="findReplaceModal" class="modal">
        <div class="modal-content">
            <h2>Find/Replace in Contacts</h2>
            <div class="form-group">
                <label for="findPattern">Find Pattern:</label>
                <input type="text" id="findPattern" placeholder="Enter text or regex pattern">
            </div>
            <div class="form-group">
                <label for="replaceWith">Replace With:</label>
                <input type="text" id="replaceWith" placeholder="Replacement text">
            </div>
            <div class="form-group">
                <label for="columnSelect">Apply to Column:</label>
                <select id="columnSelect">
                    <option value="name">Name</option>
                    <option value="first_name">First Name</option>
                    <option value="last_name">Last Name</option>
                    <option value="number">Phone Number</option>
                    <option value="number_type">Number Type</option>
                    <option value="organization">Organization</option>
                    <option value="group">Group</option>
                    <option value="context">Context</option>
                    <option value="type">Type</option>
                </select>
            </div>
            <div class="form-group">
                <label>
                    <input type="checkbox" id="useRegex"> Use Regular Expression (Regex)
                </label>
            </div>
            <div class="form-group">
                <label>
                    <input type="checkbox" id="caseSensitive"> Case Sensitive
                </label>
            </div>
            <div class="form-group">
                <label for="scopeSelect">Scope:</label>
                <select id="scopeSelect">
                    <option value="all">All Contacts</option>
                    <option value="selected">Selected Contact Only</option>
                </select>
            </div>
            <div class="form-group">
                <button type="button" class="btn-primary" onclick="executeReplace()">Replace</button>
                <button type="button" class="btn-secondary" onclick="previewReplace()">Preview</button>
                <button type="button" class="btn-secondary" onclick="hideFindReplaceModal()">Cancel</button>
            </div>
        </div>
    </div>

    <script>
        let contacts = [];
        let selectedIndex = -1;
        let editingIndex = -1;

        // Load contacts when page loads
        document.addEventListener('DOMContentLoaded', loadContacts);

        // Search functionality
        document.getElementById('searchBox').addEventListener('input', filterContacts);

        async function loadContacts() {
            try {
                const response = await fetch('/api/contacts');
                contacts = await response.json();
                displayContacts(contacts);
                showStatus('Showing ' + contacts.length + ' contacts from memory', 'success');
            } catch (error) {
                showStatus('Failed to load contacts: ' + error.message, 'error');
            }
        }

        async function refreshFromFile() {
            try {
                const refreshResponse = await fetch('/api/refresh');
                const refreshResult = await refreshResponse.json();
                
                if (refreshResult.success) {
                    const response = await fetch('/api/contacts');
                    contacts = await response.json();
                    displayContacts(contacts);
                    showStatus(refreshResult.message, 'success');
                } else {
                    showStatus('Failed to refresh from file', 'error');
                }
            } catch (error) {
                showStatus('Failed to refresh: ' + error.message, 'error');
            }
        }

        async function loadXMLFile(fileInput) {
            try {
                const file = fileInput.files[0];
                if (!file) {
                    showStatus('No file selected', 'error');
                    return;
                }
                
                if (!file.name.toLowerCase().endsWith('.xml')) {
                    showStatus('Please select an XML file', 'error');
                    return;
                }

                const reader = new FileReader();
                reader.onload = async function(e) {
                    try {
                        const xmlContent = e.target.result;
                        
                        const response = await fetch('/api/load-xml', {
                            method: 'POST',
                            headers: {
                                'Content-Type': 'application/json'
                            },
                            body: JSON.stringify({ xmlContent: xmlContent })
                        });
                        
                        const result = await response.json();
                        
                        if (result.success) {
                            // Refresh the contact display
                            const contactsResponse = await fetch('/api/contacts');
                            contacts = await contactsResponse.json();
                            displayContacts(contacts);
                            showStatus(result.message, 'success');
                        } else {
                            showStatus(result.message, 'error');
                        }
                    } catch (error) {
                        showStatus('Error loading XML file: ' + error.message, 'error');
                    }
                };
                
                reader.readAsText(file);
                // Clear the file input so the same file can be selected again
                fileInput.value = '';
                
            } catch (error) {
                showStatus('Error reading file: ' + error.message, 'error');
            }
        }

        function displayContacts(contactsToShow) {
            const tbody = document.getElementById('contactsBody');
            tbody.innerHTML = '';
            
            contactsToShow.forEach((contact, index) => {
                const row = tbody.insertRow();
                row.onclick = () => selectContact(index);
                
                // Display name - use last_name if name is empty
                let displayName = contact.name || '';
                if (!displayName && contact.last_name) {
                    displayName = contact.last_name;
                }
                
                row.insertCell(0).textContent = contact.index || '';
                row.insertCell(1).textContent = displayName;
                row.insertCell(2).textContent = contact.number || '';
                row.insertCell(3).textContent = contact.number_type || '';
                row.insertCell(4).textContent = contact.first_name || '';
                row.insertCell(5).textContent = contact.last_name || '';
                row.insertCell(6).textContent = contact.organization || '';
                row.insertCell(7).textContent = contact.group || '';
                row.insertCell(8).textContent = contact.context || '';
            });
        }

        function selectContact(index) {
            selectedIndex = index;
            
            // Update row highlighting
            document.querySelectorAll('#contactsBody tr').forEach((row, i) => {
                row.classList.toggle('selected', i === index);
            });
            
            // Enable/disable buttons
            document.getElementById('editBtn').disabled = false;
            document.getElementById('deleteBtn').disabled = false;
        }

        function filterContacts() {
            const searchTerm = document.getElementById('searchBox').value.toLowerCase();
            const filtered = contacts.filter(contact => {
                return Object.values(contact).some(value => 
                    value && value.toString().toLowerCase().includes(searchTerm)
                );
            });
            displayContacts(filtered);
        }

        async function loadDropdownOptions() {
            // Load group options
            try {
                const groupResponse = await fetch('/api/field-values/group');
                const groupResult = await groupResponse.json();
                if (groupResult.success) {
                    const groupSelect = document.getElementById('group');
                    groupSelect.innerHTML = '<option value="">Select group...</option>';
                    groupResult.values.forEach(value => {
                        const option = document.createElement('option');
                        option.value = value;
                        option.textContent = value;
                        groupSelect.appendChild(option);
                    });
                }
            } catch (error) {
                console.error('Error loading group options:', error);
            }
            
            // Load context options
            try {
                const contextResponse = await fetch('/api/field-values/context');
                const contextResult = await contextResponse.json();
                if (contextResult.success) {
                    const contextSelect = document.getElementById('context');
                    contextSelect.innerHTML = '<option value="">Select context...</option>';
                    contextResult.values.forEach(value => {
                        const option = document.createElement('option');
                        option.value = value;
                        option.textContent = value;
                        contextSelect.appendChild(option);
                    });
                }
            } catch (error) {
                console.error('Error loading context options:', error);
            }
        }

        function showAddModal() {
            editingIndex = -1;
            document.getElementById('modalTitle').textContent = 'Add Contact';
            document.getElementById('contactForm').reset();
            loadDropdownOptions();
            document.getElementById('contactModal').style.display = 'block';
        }

        function editContact() {
            if (selectedIndex === -1) return;
            
            editingIndex = selectedIndex;
            const contact = contacts[selectedIndex];
            
            document.getElementById('modalTitle').textContent = 'Edit Contact';
            
            // Load dropdown options first
            loadDropdownOptions().then(() => {
                // Fill form with contact data
                Object.keys(contact).forEach(key => {
                    const field = document.getElementById(key);
                    if (field) {
                        field.value = contact[key] || '';
                    }
                });
            });
            
            document.getElementById('contactModal').style.display = 'block';
        }

        async function deleteContact() {
            if (selectedIndex === -1) return;
            
            // Use simple confirm
            if (!confirm('Are you sure you want to delete this contact?')) return;
            
            try {
                // Use the simple array index for deletion
                const response = await fetch(`/api/contacts/${selectedIndex}`, {
                    method: 'DELETE'
                });
                const result = await response.json();
                
                if (result.success) {
                    showStatus(result.message + ' - Click "Save Changes" to save to file', 'success');
                    loadContacts(); // Refresh the display
                    selectedIndex = -1;
                    document.getElementById('editBtn').disabled = true;
                    document.getElementById('deleteBtn').disabled = true;
                } else {
                    showStatus(result.message, 'error');
                }
            } catch (error) {
                showStatus('Failed to delete contact: ' + error.message, 'error');
            }
        }

        function hideModal() {
            document.getElementById('contactModal').style.display = 'none';
        }

        // Handle contact form submission
        document.getElementById('contactForm').addEventListener('submit', async function(e) {
            e.preventDefault();
            
            const formData = new FormData(this);
            const contactData = {};
            for (let [key, value] of formData.entries()) {
                contactData[key] = value;
            }
            
            try {
                let response;
                if (editingIndex === -1) {
                    // Add new contact
                    response = await fetch('/api/contacts', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(contactData)
                    });
                } else {
                    // Update existing contact - use simple array index
                    response = await fetch(`/api/contacts/${editingIndex}`, {
                        method: 'PUT',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify(contactData)
                    });
                }
                
                const result = await response.json();
                
                if (result.success) {
                    showStatus(result.message + ' - Click "Save Changes" to save to file', 'success');
                    hideModal();
                    loadContacts();
                } else {
                    showStatus(result.message, 'error');
                }
            } catch (error) {
                showStatus('Failed to save contact: ' + error.message, 'error');
            }
        });

        async function saveChanges() {
            try {
                const response = await fetch('/api/save');
                const result = await response.json();
                
                if (result.success) {
                    showStatus(result.message, 'success');
                } else {
                    showStatus(result.message, 'error');
                }
            } catch (error) {
                showStatus('Failed to save changes: ' + error.message, 'error');
            }
        }

        async function exportCSV() {
            try {
                const response = await fetch('/api/export');
                if (response.ok) {
                    const blob = await response.blob();
                    const url = window.URL.createObjectURL(blob);
                    const a = document.createElement('a');
                    a.style.display = 'none';
                    a.href = url;
                    a.download = 'telefonbuch.csv';
                    document.body.appendChild(a);
                    a.click();
                    window.URL.revokeObjectURL(url);
                    showStatus('CSV exported successfully', 'success');
                } else {
                    showStatus('Failed to export CSV', 'error');
                }
            } catch (error) {
                showStatus('Failed to export CSV: ' + error.message, 'error');
            }
        }

        function showStatus(message, type) {
            const statusDiv = document.getElementById('statusDiv');
            statusDiv.textContent = message;
            statusDiv.className = 'status ' + type;
            statusDiv.style.display = 'block';
            
            setTimeout(() => {
                statusDiv.style.display = 'none';
            }, 5000);
        }

        function showFindReplaceModal() {
            document.getElementById('findReplaceModal').style.display = 'block';
        }

        function hideFindReplaceModal() {
            document.getElementById('findReplaceModal').style.display = 'none';
            // Clear form
            document.getElementById('findPattern').value = '';
            document.getElementById('replaceWith').value = '';
            document.getElementById('useRegex').checked = false;
            document.getElementById('caseSensitive').checked = false;
            document.getElementById('scopeSelect').value = 'all';
        }

        async function previewReplace() {
            const findPattern = document.getElementById('findPattern').value;
            const replaceWith = document.getElementById('replaceWith').value;
            const column = document.getElementById('columnSelect').value;
            const useRegex = document.getElementById('useRegex').checked;
            const caseSensitive = document.getElementById('caseSensitive').checked;
            const scope = document.getElementById('scopeSelect').value;

            if (!findPattern) {
                showStatus('Please enter a find pattern', 'error');
                return;
            }

            try {
                const requestData = {
                    find_pattern: findPattern,
                    replace_with: replaceWith,
                    column: column,
                    use_regex: useRegex,
                    case_sensitive: caseSensitive,
                    scope: scope,
                    selected_index: scope === 'selected' ? selectedIndex : -1,
                    preview_only: true
                };

                const response = await fetch('/api/find-replace', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(requestData)
                });

                const result = await response.json();

                if (result.success) {
                    showStatus(`Preview: Would replace ${result.matches_count} occurrence(s) in ${result.contacts_affected} contact(s)`, 'success');
                } else {
                    showStatus(result.message, 'error');
                }
            } catch (error) {
                showStatus('Preview failed: ' + error.message, 'error');
            }
        }

        async function executeReplace() {
            const findPattern = document.getElementById('findPattern').value;
            const replaceWith = document.getElementById('replaceWith').value;
            const column = document.getElementById('columnSelect').value;
            const useRegex = document.getElementById('useRegex').checked;
            const caseSensitive = document.getElementById('caseSensitive').checked;
            const scope = document.getElementById('scopeSelect').value;

            if (!findPattern) {
                showStatus('Please enter a find pattern', 'error');
                return;
            }

            if (scope === 'selected' && selectedIndex === -1) {
                showStatus('Please select a contact first', 'error');
                return;
            }

            try {
                const requestData = {
                    find_pattern: findPattern,
                    replace_with: replaceWith,
                    column: column,
                    use_regex: useRegex,
                    case_sensitive: caseSensitive,
                    scope: scope,
                    selected_index: scope === 'selected' ? selectedIndex : -1,
                    preview_only: false
                };

                const response = await fetch('/api/find-replace', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(requestData)
                });

                const result = await response.json();

                if (result.success) {
                    showStatus(`Successfully replaced ${result.matches_count} occurrence(s) in ${result.contacts_affected} contact(s) - Click "Save Changes" to save to file`, 'success');
                    hideFindReplaceModal();
                    loadContacts(); // Refresh display
                } else {
                    showStatus(result.message, 'error');
                }
            } catch (error) {
                showStatus('Replace operation failed: ' + error.message, 'error');
            }
        }
    </script>
</body>
</html>'''
    
    with open('templates/index.html', 'w', encoding='utf-8') as f:
        f.write(html_template)
    
    print("🚀 Starting Phone Book Manager Web Application")
    print("📱 Open your browser and go to: http://localhost:8080")
    print("✨ Features:")
    print("   - View all contacts in a table")
    print("   - Add new contacts")
    print("   - Edit existing contacts")
    print("   - Delete contacts")
    print("   - Search/filter contacts")
    print("   - Save changes to XML")
    print("   - Export to CSV")
    print()
    
    app.run(debug=True, host='0.0.0.0', port=8080)