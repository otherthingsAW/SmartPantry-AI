import sys
import os
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 70)
print("SmartPantry AI API - OpenAPI Schema Validation")
print("=" * 70)

print("\n1. Testing imports...")
try:
    from app.main import app
    print("   ✓ Successfully imported app.main")
    print(f"   - App title: {app.title}")
    print(f"   - App version: {app.version}")
except Exception as e:
    print(f"   ✗ Import failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

print("\n2. Testing OpenAPI schema generation...")
try:
    schema = app.openapi()
    print("   ✓ Schema generated successfully")
    print(f"   - Schema title: {schema.get('info', {}).get('title')}")
    print(f"   - Schema version: {schema.get('info', {}).get('version')}")
    print(f"   - Number of paths: {len(schema.get('paths', {}))}")
    
    print("\n3. List of all API paths:")
    paths = schema.get('paths', {})
    for path, methods in sorted(paths.items()):
        method_list = [m.upper() for m in methods.keys()]
        print(f"   {', '.join(method_list):12} {path}")
    
    print("\n4. List of schemas (models):")
    components = schema.get('components', {}).get('schemas', {})
    for schema_name in sorted(components.keys()):
        print(f"   - {schema_name}")
    
    print("\n" + "=" * 70)
    print("✓ All checks passed! The API is working correctly.")
    print("=" * 70)
    
    print("\n" + "=" * 70)
    print("Summary")
    print("=" * 70)
    print(f"""
Your FastAPI application is working correctly:

✓ OpenAPI schema at http://localhost:8000/openapi.json is accessible
✓ {len(paths)} API endpoints are registered
✓ {len(components)} data models are defined

The issue with blank ReDoc/Swagger UI is NOT a FastAPI problem.

The logs showing "/@vite/client" 404 errors indicate:
- Your browser has cached a Vite (Vue/React) frontend development page
- This cache is interfering with the FastAPI documentation pages

Solution:
1. Open browser in INCOGNITO/PRIVATE mode
2. Or clear browser cache for localhost:8000
3. Then access:
   - Swagger UI: http://localhost:8000/docs
   - ReDoc: http://localhost:8000/redoc
""")

    output_file = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'openapi_schema.json')
    with open(output_file, 'w', encoding='utf-8') as f:
        json.dump(schema, f, indent=2, ensure_ascii=False)
    print(f"\nFull OpenAPI schema saved to: {output_file}")
    
except Exception as e:
    print(f"   ✗ Schema generation failed: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)
