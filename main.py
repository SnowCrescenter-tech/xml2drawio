import argparse
import sys
import os
from plantuml2drawio.converter import PlantUMLToDrawio

def main():
    parser = argparse.ArgumentParser(description="Convert PlantUML to Draw.io XML")
    parser.add_argument("-i", "--input", help="Input PlantUML file", required=True)
    parser.add_argument("-o", "--output", help="Output Draw.io XML file", required=True)
    
    args = parser.parse_args()
    
    if not os.path.exists(args.input):
        print(f"Error: Input file '{args.input}' not found.")
        sys.exit(1)
        
    try:
        with open(args.input, "r", encoding="utf-8") as f:
            puml_text = f.read()
            
        converter = PlantUMLToDrawio()
        xml_output = converter.convert(puml_text)
        
        with open(args.output, "w", encoding="utf-8") as f:
            f.write(xml_output)
            
        print(f"Successfully converted '{args.input}' to '{args.output}'")
        
    except Exception as e:
        print(f"Error during conversion: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == "__main__":
    main()
