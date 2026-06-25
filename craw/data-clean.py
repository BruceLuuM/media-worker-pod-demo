import csv
import re
from collections import defaultdict
import os

def identify_data_columns(row):
    """Identify which columns contain actual data vs metadata"""
    data_columns = {}
    
    for idx, cell in enumerate(row):
        if not cell or not isinstance(cell, str):
            continue
        
        cell_clean = cell.strip()
        
        # Map Portuguese headers to English column names
        if cell_clean in ['Validide', 'Validade']:
            data_columns['validity'] = idx
        elif cell_clean == 'Preço (MT)' or cell_clean == 'Preco (MT)':
            data_columns['price'] = idx
        elif cell_clean == 'Chamadas Todas as redes (Mins)':
            data_columns['minutes_all'] = idx
        elif cell_clean == 'Chamadas Movitel (Mins)':
            data_columns['minutes_movitel'] = idx
        elif cell_clean == 'SMS Todas as redes (SMS)':
            data_columns['sms'] = idx
        elif cell_clean == 'MB':
            data_columns['mb'] = idx
        elif cell_clean == 'Inter Chamadas (Mins)':
            data_columns['inter_min'] = idx
        elif cell_clean == 'Dados Roaming (MB)':
            data_columns['roaming_mb'] = idx
        elif cell_clean == 'Chamadas para 8 paises (MT/Min)':
            data_columns['intl_rate'] = idx
        elif cell_clean == 'Tarifa após esgotar todos os benefícios':
            data_columns['post_rate'] = idx
        elif cell_clean == 'Chamadas Fora da rede (MT/Min)':
            data_columns['other_network_rate'] = idx
        elif cell_clean == 'Chamadas Movitel (MT/Min)':
            data_columns['movitel_rate'] = idx
        elif cell_clean == 'Dados (MT/MB)':
            data_columns['data_rate'] = idx
        elif cell_clean == 'Tipo':
            data_columns['type'] = idx
        elif cell_clean == 'Valor' or cell_clean == 'Valor (Mt)':
            data_columns['value'] = idx
        elif cell_clean == 'Produto':
            data_columns['product'] = idx
    
    return data_columns

def clean_cell_value(cell):
    """Clean cell value - remove quotes, handle numbers"""
    if not cell or cell == '' or cell == '-' or cell == '—':
        return ''
    
    cell = str(cell).strip()
    
    # Remove quotes
    if cell.startswith('"') and cell.endswith('"'):
        cell = cell[1:-1]
    
    return cell

def extract_tables_properly(input_file, output_dir="extracted_tables"):
    """Extract tables properly by identifying actual data rows and columns"""
    
    os.makedirs(output_dir, exist_ok=True)
    
    with open(input_file, 'r', encoding='utf-8-sig') as f:
        reader = csv.reader(f)
        rows = list(reader)
    
    print(f"Total rows: {len(rows)}")
    
    # Define table sections and their patterns
    sections = {
        '1_All_Networks_Basic': {
            'pattern': '1. Chamadas Todas Redes + Dados + SMS Todas Redes',
            'headers': ['Validide', 'Chamadas Todas as redes (Mins)', 'Preço (MT)', 'SMS Todas as redes (SMS)', 'MB', 'Tarifa após esgotar todos os benefícios']
        },
        '2_Movitel_Only_Basic': {
            'pattern': '2. Chamadas Movitel + Dados + SMS Todas Redes',
            'headers': ['Validide', 'Chamadas Movitel (Mins)', 'Preço (MT)', 'SMS Todas as redes (SMS)', 'MB', 'Tarifa após esgotar todos os benefícios']
        },
        '3_All_Networks_International': {
            'pattern': '3. Chamadas Todas Redes + Dados + SMS Todas Redes + Minutos internacionas + Dados Roaming',
            'headers': ['Validide', 'Chamadas Todas as redes (Mins)', 'Preço (MT)', 'SMS Todas as redes (SMS)', 'MB', 'Inter Chamadas (Mins)', 'Dados Roaming (MB)', 'Chamadas para 8 paises (MT/Min)', 'Tarifa após esgotar todos os benefícios']
        },
        '4_Movitel_International': {
            'pattern': '4. Chamadas Movitel + Dados + SMS Todas Redes + Minutos internacionas + Dados Roaming',
            'headers': ['Validide', 'Chamadas Movitel (Mins)', 'Preço (MT)', 'SMS Todas as redes (SMS)', 'MB', 'Inter Chamadas (Mins)', 'Dados Roaming (MB)', 'Chamadas para 8 paises (MT/Min)', 'Tarifa após esgotar todos os benefícios']
        },
        '5_Unlimited_Movitel': {
            'pattern': '1. Chamadas Movitel Ilimitadas + Dados + SMS Todas redes Ilimitadas',
            'headers': ['Validide', 'Chamadas Movitel (Mins)', 'SMS Todas as redes (SMS)', 'MB', 'Tarifa após esgotar todos os benefícios', 'Preço (MT)']
        },
        '6_Unlimited_All_Networks': {
            'pattern': '2. Chamadas Todas redes Ilimitadas + Dados + SMS Todas redes Ilimitadas',
            'headers': ['Validide', 'Chamadas Todas as redes (Mins)', 'SMS Todas as redes (SMS)', 'MB', 'Tarifa após esgotar todos os benefícios', 'Preço (MT)']
        },
        '7_Data_Only': {
            'pattern': '1. Dados',
            'headers': ['Preço (MT)', 'Validide', 'MB', 'Tarifa apos esgotar todos os beneficios']
        },
        '8_Call_Only': {
            'pattern': '2. Liga Manigue',
            'headers': ['Chamadas Movitel (Mins)', 'Validide', 'Preço (MT)', 'Tarifa após esgotar todos os benefícios']
        },
        '9_Social_Media': {
            'pattern': 'Preco unitario (MT/MB)',
            'headers': ['Preço (MT)', 'Validide', 'MB', 'Tarifa apos esgotar todos os beneficios', 'Apps']
        },
        '10_International_Roaming': {
            'pattern': '2. Dados + SMS Internacions + Minutos Internacionas + Dados Roaming',
            'headers': ['Validide', 'MB', 'Inter SMS', 'Tarifa apos esgotar todos os beneficios', 'Preço (MT)', 'Dados Roaming (MB)', 'Inter Chamadas (MIN)']
        }
    }
    
    all_packages = []
    current_section = None
    current_headers_map = None
    in_data_section = False
    
    for row_idx, row in enumerate(rows):
        if not row:
            continue
        
        row_str = ' '.join(str(cell) for cell in row if cell)
        
        # Check for section start
        for section_key, section_info in sections.items():
            if section_info['pattern'] in row_str:
                current_section = section_key
                current_headers_map = None
                in_data_section = False
                print(f"\n📦 Found section: {section_key}")
                break
        
        # Look for header row within this section
        if current_section and not current_headers_map:
            # Check if this row contains expected headers
            headers_found = {}
            for col_idx, cell in enumerate(row):
                if cell and isinstance(cell, str):
                    cell_clean = cell.strip()
                    for expected_header in sections[current_section]['headers']:
                        if cell_clean == expected_header:
                            headers_found[expected_header] = col_idx
            
            # If we found at least 3 expected headers, use this as header row
            if len(headers_found) >= 3:
                current_headers_map = headers_found
                in_data_section = True
                print(f"  📋 Found {len(headers_found)} headers: {list(headers_found.keys())}")
                continue
        
        # If we have headers and are in data section, extract data
        if current_section and current_headers_map and in_data_section:
            # Check if this is a data row (has validity or numeric values)
            is_data = False
            validity = None
            
            # Check for validity patterns
            for cell in row[:10]:
                if cell and isinstance(cell, str):
                    cell_clean = cell.strip()
                    if cell_clean in ['1D', '7D', '30D', 'AM', 'infinito', 'infinite']:
                        validity = cell_clean
                        is_data = True
                        break
                    elif 'hora' in cell_clean or 'horas' in cell_clean:
                        validity = cell_clean
                        is_data = True
                        break
                    elif cell_clean == '0h-12h':
                        validity = cell_clean
                        is_data = True
                        break
            
            # Also check if row has multiple numbers (likely data)
            numeric_count = 0
            for cell in row:
                if cell and isinstance(cell, str):
                    cleaned = cell.replace('"', '').replace(',', '').strip()
                    if re.match(r'^[\d\.]+$', cleaned) and cleaned not in ['1D', '7D', '30D']:
                        numeric_count += 1
            
            if numeric_count >= 2:
                is_data = True
            
            if is_data:
                # Extract package data based on header mapping
                package = {
                    'section': current_section,
                    'validity': validity or ''
                }
                
                # Map each header to its column value
                for header, col_idx in current_headers_map.items():
                    if col_idx < len(row):
                        value = clean_cell_value(row[col_idx])
                        
                        # Map to English column names
                        if header == 'Validide' or header == 'Validade':
                            package['validity'] = value
                        elif header == 'Preço (MT)' or header == 'Preco (MT)':
                            package['price_mt'] = value
                        elif header == 'Chamadas Todas as redes (Mins)':
                            package['minutes_all_networks'] = value
                        elif header == 'Chamadas Movitel (Mins)':
                            package['minutes_movitel'] = value
                        elif header == 'SMS Todas as redes (SMS)':
                            package['sms'] = value
                        elif header == 'MB':
                            package['mb_data'] = value
                        elif header == 'Inter Chamadas (Mins)':
                            package['international_minutes'] = value
                        elif header == 'Dados Roaming (MB)':
                            package['roaming_mb'] = value
                        elif header == 'Tarifa após esgotar todos os benefícios' or header == 'Tarifa apos esgotar todos os beneficios':
                            package['post_bundle_rates'] = value
                        elif header == 'Apps':
                            package['apps'] = value
                
                # Only add if we have at least one data field
                if package.get('price_mt') or package.get('mb_data') or package.get('minutes_all_networks') or package.get('minutes_movitel'):
                    all_packages.append(package)
        
        # Check for end of data section (next section header or end of file)
        if current_section and in_data_section and row_idx + 1 < len(rows):
            next_row_str = ' '.join(str(cell) for cell in rows[row_idx + 1] if cell)
            # If next row starts a new section or is empty for many rows, end current section
            next_section = any(section_info['pattern'] in next_row_str for section_info in sections.values())
            if next_section:
                in_data_section = False
                print(f"  ✅ Extracted {len([p for p in all_packages if p.get('section') == current_section])} packages from this section")
    
    # Write all packages to a master CSV
    print("\n" + "="*60)
    print(f"Total packages extracted: {len(all_packages)}")
    
    if all_packages:
        fieldnames = ['section', 'validity', 'price_mt', 'minutes_all_networks', 'minutes_movitel', 
                     'sms', 'mb_data', 'international_minutes', 'roaming_mb', 'post_bundle_rates', 'apps']
        
        master_file = f"{output_dir}/ALL_PACKAGES_MASTER.csv"
        with open(master_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            for p in all_packages:
                writer.writerow(p)
        
        print(f"📁 Master file: {master_file}")
        
        # Also create separate files per section
        by_section = defaultdict(list)
        for p in all_packages:
            by_section[p['section']].append(p)
        
        for section_name, packages in by_section.items():
            section_file = f"{output_dir}/{section_name}.csv"
            with open(section_file, 'w', newline='', encoding='utf-8') as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for p in packages:
                    writer.writerow(p)
            print(f"  ✓ {section_name}.csv - {len(packages)} packages")
        
        # Print summary by section
        print("\n📊 Summary by section:")
        for section_name, packages in sorted(by_section.items()):
            print(f"  {section_name}: {len(packages)} packages")
    
    return all_packages

if __name__ == "__main__":
    input_file = "movitel_packages.csv"
    output_dir = "extracted_tables_2"
    
    try:
        packages = extract_tables_properly(input_file, output_dir)
        print(f"\n✅ Success! Extracted {len(packages)} packages total.")
        print(f"📁 Output directory: {output_dir}/")
    except FileNotFoundError:
        print(f"❌ File not found: {input_file}")
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()