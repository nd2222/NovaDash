import os
import re
import xml.etree.ElementTree as ET
from deep_translator import GoogleTranslator

translator = GoogleTranslator(source='en', target='ko')

# 1. strings.xml 번역 (values-ko/strings.xml 생성)
def translate_strings_xml():
    source_file = 'app/src/main/res/values/strings.xml'
    target_dir = 'app/src/main/res/values-ko'
    target_file = os.path.join(target_dir, 'strings.xml')

    if not os.path.exists(source_file):
        print("strings.xml 파일이 없어 코드 번역만 진행합니다.")
        return

    os.makedirs(target_dir, exist_ok=True)
    tree = ET.parse(source_file)
    root = tree.getroot()
    new_root = ET.Element('resources')

    for elem in root.findall('string'):
        if elem.get('translatable') == 'false':
            continue
        name = elem.get('name')
        text = elem.text
        if text and text.strip():
            placeholders = re.findall(r'(%\d*\$?[sdif]|\\n|\\\'|\\")', text)
            protected = text
            for i, ph in enumerate(placeholders):
                protected = protected.replace(ph, f'__PH_{i}__', 1)
            try:
                translated = translator.translate(protected)
                for i, ph in enumerate(placeholders):
                    translated = translated.replace(f'__PH_{i}__', ph)
                translated = re.sub(r"(?<!\\)'", r"\'", translated)
            except Exception:
                translated = text

            new_elem = ET.SubElement(new_root, 'string', name=name)
            new_elem.text = translated

    new_tree = ET.ElementTree(new_root)
    ET.indent(new_tree, space="    ")
    new_tree.write(target_file, encoding='utf-8', xml_declaration=True)
    print("1단계 완료: values-ko/strings.xml 생성됨")

# 2. UI 코드(.kt, .java) 내 하드코딩된 영어 텍스트 직접 한국어로 변환
def translate_hardcoded_ui():
    src_dir = 'app/src/main/java'
    if not os.path.exists(src_dir):
        return

    # Text("..."), title = "...", summary = "..." 등 화면 표시용 문자열 패턴
    ui_pattern = re.compile(r'((?:Text|title|summary|label|hint|message|text)\s*[\(=]\s*")([A-Za-z][^"\\]{1,100})(")')

    def replace_match(match):
        prefix, eng_text, suffix = match.groups()
        # 변수 기호($, %)나 URL, 파일 경로처럼 보이는 텍스트는 제외
        if any(skip in eng_text for skip in ['$', '%', 'http', '://', '/', '_']):
            return match.group(0)
        try:
            ko_text = translator.translate(eng_text)
            ko_text = ko_text.replace('"', '\\"')
            return f'{prefix}{ko_text}{suffix}'
        except Exception:
            return match.group(0)

    count = 0
    for root_dir, _, files in os.walk(src_dir):
        for file in files:
            if file.endswith(('.kt', '.java')):
                file_path = os.path.join(root_dir, file)
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()

                new_content, num_subs = ui_pattern.subn(replace_match, content)
                if num_subs > 0:
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(new_content)
                    count += num_subs

    print(f"2단계 완료: UI 코드 내 영어 문장 {count}개 한국어 변환됨")

if __name__ == '__main__':
    translate_strings_xml()
    translate_hardcoded_ui()
