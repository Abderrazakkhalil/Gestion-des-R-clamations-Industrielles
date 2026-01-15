"""
Initialize visual dataset with default classes and mappings.
Run this once to set up the visual annotation system.
"""

import sys
sys.path.insert(0, 'c:/Users/khali/OneDrive/Bureau/GESTION_REC/backend')

from src.core.visual_dataset_db import (
    get_all_visual_object_classes, 
    create_visual_object_class,
    get_visual_db_connection
)

def main():
    # Check existing classes
    classes = get_all_visual_object_classes(active_only=False)
    print(f'Existing visual classes: {len(classes)}')
    for c in classes:
        print(f'  - {c["name"]}: {c["display_name"]}')

    class_ids = {c["name"]: c["id"] for c in classes}

    # If no classes exist, create default ones for each complaint type
    if len(classes) == 0:
        print('\nCreating default visual classes...')
        default_classes = [
            ('maintenance_defect', 'Défaut Maintenance', 'Défaut visible lié à la maintenance', '#F97316'),
            ('quality_issue', 'Problème Qualité', 'Défaut de qualité visible', '#A855F7'),
            ('it_damage', 'Dégât IT', 'Équipement IT endommagé', '#3B82F6'),
            ('logistics_damage', 'Dégât Logistique', 'Dommage de transport/stockage', '#22C55E'),
            ('sav_defect', 'Défaut SAV', 'Défaut signalé pour SAV', '#EAB308'),
            ('hse_hazard', 'Danger HSE', 'Situation dangereuse visible', '#EF4444'),
            ('general_defect', 'Défaut Général', 'Défaut général visible', '#6B7280'),
        ]
        for name, display, desc, color in default_classes:
            try:
                result = create_visual_object_class(name, display, desc, color)
                class_ids[name] = result["id"]
                print(f'  Created: {name} -> {result["id"]}')
            except Exception as e:
                print(f'  Error creating {name}: {e}')
    
    # Refresh classes after creation
    classes = get_all_visual_object_classes(active_only=False)
    class_ids = {c["name"]: c["id"] for c in classes}
    
    # Check and create mappings
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM complaint_visual_mapping')
    mappings = cursor.fetchall()
    print(f'\nExisting mappings: {len(mappings)}')
    
    if len(mappings) == 0 and len(class_ids) > 0:
        print('\nCreating default complaint type to visual class mappings...')
        
        # Map each complaint type to its corresponding visual class
        complaint_mappings = [
            ('Maintenance', 'maintenance_defect'),
            ('Qualité', 'quality_issue'),
            ('IT', 'it_damage'),
            ('Logistique', 'logistics_damage'),
            ('SAV', 'sav_defect'),
            ('HSE', 'hse_hazard'),
            ('Classification', 'general_defect'),
        ]
        
        for complaint_type, class_name in complaint_mappings:
            if class_name in class_ids:
                try:
                    cursor.execute(
                        'INSERT INTO complaint_visual_mapping (complaint_type, visual_object_class_id) VALUES (?, ?)',
                        (complaint_type, class_ids[class_name])
                    )
                    print(f'  Mapped: {complaint_type} -> {class_name}')
                except Exception as e:
                    print(f'  Error mapping {complaint_type}: {e}')
        
        conn.commit()
    
    conn.close()
    
    # Final verification
    print('\n=== Final State ===')
    classes = get_all_visual_object_classes(active_only=False)
    print(f'Visual classes: {len(classes)}')
    
    conn = get_visual_db_connection()
    cursor = conn.cursor()
    cursor.execute('SELECT * FROM complaint_visual_mapping')
    mappings = cursor.fetchall()
    print(f'Mappings: {len(mappings)}')
    
    cursor.execute('SELECT * FROM annotated_images')
    images = cursor.fetchall()
    print(f'Annotated images: {len(images)}')
    conn.close()

if __name__ == "__main__":
    main()
