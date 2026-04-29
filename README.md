# SNOM Phone Book Manager

A modern web-based phone book management application built with Flask and Python. Manage your contacts through an intuitive web interface with advanced features like find/replace, CSV export, and XML file loading.

## Features

### 🏠 **Core Functionality**
- **Add/Edit/Delete Contacts**: Full CRUD operations for contact management
- **Smart Search**: Real-time search across all contact fields
- **Memory-based Editing**: Safe editing with manual save control
- **Data Validation**: Input validation and error handling

### 🔍 **Advanced Features**
- **Find/Replace with Regex**: Bulk text operations with regex support and column selection
- **CSV Export**: Export contacts to CSV with customizable headers
- **XML File Loading**: Load phone book data from XML files
- **Context & Group Management**: Dropdown selectors for organized contact categorization

### 🛡️ **Safety Features**
- **Automatic Backups**: Creates backups before every save operation
- **Error Recovery**: Robust error handling with user feedback
- **Data Integrity**: Proper XML validation and safe file operations

## Installation

1. **Clone the repository**:
```bash
git clone https://github.com/yourusername/SNOM_PhoneBookManager.git
cd SNOM_PhoneBookManager
```

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Run the application**:
```bash
python3 phonebook_webapp.py
```

4. **Open your browser** and navigate to `http://localhost:8080`

## Usage

### Quick Start
1. The app automatically loads `telefonbuch.xml` if it exists in the same directory
2. Use "Load XML" button to import phone book files from other locations
3. Add, edit, or delete contacts using the intuitive web interface
4. Use "Save Changes" to persist your modifications to the XML file

### Advanced Operations
- **Find/Replace**: Use regex patterns to bulk-modify contact data across specific columns
- **CSV Export**: Export your contacts with clean formatting (excludes internal fields)
- **Context Management**: Organize contacts with context values (defaults to "line1")
- **Group Organization**: Categorize contacts using the group field

## File Structure

```
SNOM_PhoneBookManager/
├── phonebook_webapp.py       # Main Flask application
├── telefonbuch_example.xml   # Example phone book data
├── requirements.txt          # Python dependencies
├── .gitignore               # Git ignore patterns
└── README.md                # This file
```

## XML Format

The application uses a simple XML format:
```xml
<tbook e="2">
  <item context="line1" type="" fav="false" mod="true" index="1">
    <name>John Doe</name>
    <number>1234567890</number>
    <number_type>mobile</number_type>
    <first_name>John</first_name>
    <last_name>Doe</last_name>
    <organization>Company</organization>
    <group>work</group>
  </item>
</tbook>
```

## Requirements

- Python 3.7+
- Flask 3.1.3+
- Modern web browser

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/new-feature`)
3. Commit your changes (`git commit -am 'Add new feature'`)
4. Push to the branch (`git push origin feature/new-feature`)
5. Create a Pull Request

## License

This project is open source and available under the [MIT License](LICENSE).

## Support

If you encounter any issues or have questions, please open an issue on GitHub.

---

**Built with ❤️ using Flask and Python**