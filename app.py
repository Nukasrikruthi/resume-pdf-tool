import streamlit as st
import PyPDF2
import pandas as pd
from typing import List, Dict, Tuple
import re
from pathlib import Path

# # Page configuration
# st.set_page_config(
#     page_title="Resume PDF Reader & Keyword Search",
#     page_icon="",
#     layout="wide",
#     initial_sidebar_state="collapsed"
# )

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header { font-size: 2.5rem; font-weight: bold; color: #1f77b4; }
    .search-panel { background-color: #f0f2f6; padding: 2rem; border-radius: 10px; margin-bottom: 2rem; }
    .upload-stats { background-color: #e8f4fd; padding: 1.5rem; border-radius: 8px; border-left: 5px solid #1f77b4; }
    .search-result { background-color: white; padding: 1.5rem; border-radius: 8px; margin-bottom: 1rem; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }
    .highlight { background-color: #ffeb3b; font-weight: bold; padding: 2px 4px; border-radius: 3px; }
    .pdf-button { background-color: #28a745; color: white; border: none; padding: 0.5rem 1rem; border-radius: 5px; }
    .upload-button { background-color: #40de1d; color: white; border: none; padding: 0.5rem 1rem; border-radius: 5px; }

    /* Make upload section full width (if you wrapped it) */
    .upload-wrapper {
        width: 100%;
    }
    .upload-wrapper .stFileUploader {
        width: 100%;
    }
    .upload-wrapper .stFileUploader > div {
        width: 100%;
    }

    /* Style the upload/process button when it sits inside the upload wrapper */
    .upload-wrapper div.stButton > button {
        background-color: #40de1d !important;
        color: #ffffff !important;
        border-radius: 6px;
        border: none;
        padding: 0.6rem 1.2rem;
        font-weight: 600;
    }

    /* SEARCH button (primary type, no key-specific override) */
    /* You can leave it as Streamlit default or style it separately if you want */

    /* UPLOAD & PROCESS button – only this one is green */
    div.stButton > button#upload_process_btn {
        background-color: #40de1d;
        color: #ffffff;
        border-radius: 6px;
        border: none;
        padding: 0.6rem 1.2rem;
        font-weight: 600;
    }
    div.stButton > button#upload_process_btn:hover {
        background-color: #40de1d;
        color: #ffffff;
    }
    div.stButton > button#upload_process_btn:focus {
        box-shadow: 0 0 0 0.2rem rgba(40,167,69,0.4);
        outline: none;
    }
    
</style>
""", unsafe_allow_html=True)



class ResumePDFProcessor:
    def __init__(self):
        self.resumes = []  # List of dicts: {'filename': str, 'text': str, 'pages': int}
    
    def extract_text_from_pdf(self, pdf_file) -> Tuple[str, int]:
        """Extract all text from PDF and return filename + total pages"""
        text_content = ""
        total_pages = 0
        
        try:
            pdf_reader = PyPDF2.PdfReader(pdf_file)
            total_pages = len(pdf_reader.pages)
            
            for page_num, page in enumerate(pdf_reader.pages):
                text_content += page.extract_text() + "\n"
                
        except Exception as e:
            st.error(f"Error reading PDF: {str(e)}")
            return "", 0
        
        return text_content.strip(), total_pages
    
    def upload_and_process(self, uploaded_files: List) -> List[Dict]:
        """Process multiple PDF files and store in memory"""
        self.resumes = []
        
        for uploaded_file in uploaded_files:
            if uploaded_file.type != "application/pdf":
                st.warning(f"Skipping {uploaded_file.name} - not a PDF file")
                continue
            
            filename = Path(uploaded_file.name).name
            text, pages = self.extract_text_from_pdf(uploaded_file)
            
            if text:
                self.resumes.append({
                    'filename': filename,
                    'text': text,
                    'pages': pages,
                    'file': uploaded_file  # Store for download/view
                })
                st.success(f"✅ Processed: {filename} ({pages} pages)")
        
        return self.resumes
    
    def search_resumes(self, keyword: str, max_snippets: int = 3) -> List[Dict]:
        """Search all resumes for keyword and return matching results with snippets"""
        results = []
        keyword_lower = keyword.lower().strip()
        
        if not keyword_lower:
            return []
        
        for resume in self.resumes:
            matches = []
            text_lower = resume['text'].lower()
            
            # Find all occurrences and create snippets
            for match in re.finditer(re.escape(keyword_lower), text_lower):
                start = max(0, match.start() - 50)
                end = min(len(resume['text']), match.end() + 50)
                snippet = resume['text'][start:end].strip()
                
                # Highlight keyword in snippet
                highlighted_snippet = re.sub(
                    re.escape(keyword),
                    f'<span class="highlight">{keyword}</span>',
                    snippet,
                    flags=re.IGNORECASE
                )
                
                matches.append(highlighted_snippet)
                
                if len(matches) >= max_snippets:
                    break
            
            if matches:
                results.append({
                    'filename': resume['filename'],
                    'pages': resume['pages'],
                    'matches': matches,
                    'file': resume['file']
                })
        
        return results

# Initialize session state
if 'processor' not in st.session_state:
    st.session_state.processor = ResumePDFProcessor()
if 'resumes_uploaded' not in st.session_state:
    st.session_state.resumes_uploaded = False

# Main UI
st.markdown('<h1 class="main-header">SRIA Resume PDF Reader</h1>', unsafe_allow_html=True)

# === SEARCH PANEL ===
with st.container():
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # st.markdown('<div class="search-panel">', unsafe_allow_html=True)
        search_query = st.text_input(
            "🔍 Search resumes for keywords or skills...",
            placeholder="e.g., Python, React, 5+ years, AWS, remote...",
            label_visibility="collapsed"
        )
        st.markdown('</div>', unsafe_allow_html=True)
    
    with col2:
        # st.markdown('<div class="search-panel" style="height: 10px; display: flex; align-items: center; justify-content: center;">', unsafe_allow_html=True)
        if st.button("🔎 SEARCH", type="primary", use_container_width=True):
            st.session_state.trigger_search = True
        st.markdown('</div>', unsafe_allow_html=True)

# === UPLOAD PANEL ===
st.markdown("---")

st.markdown("""
<div class="upload-wrapper">     
""", unsafe_allow_html=True)

uploaded_files = st.file_uploader(
    "📤 Upload PDF Resumes",
    type="pdf",
    accept_multiple_files=True,
    help="Select multiple PDF files (max 50MB total)",
    label_visibility="visible"
)


# Left-aligned green button below uploader
process_clicked = st.button(
    "🚀 UPLOAD & PROCESS",
    key="process_upload_button"
    
)


if process_clicked and uploaded_files:
    with st.spinner("Processing resumes..."):
        st.session_state.processor.upload_and_process(uploaded_files)
        st.session_state.resumes_uploaded = True
        st.rerun()

    # Close the upload wrapper here so the process button is inside it and the
    # `.upload-wrapper div.stButton > button` CSS rule applies.
    st.markdown("</div>", unsafe_allow_html=True)

# JavaScript fallback: also apply inline styles and an id to the rendered
# Upload & Process button. This is a robust fallback if CSS selectors don't
# match because of Streamlit markup changes or ordering.
st.markdown(
    """
    <script>
    function styleUploadProcessButton(){
        try{
            const buttons = Array.from(document.querySelectorAll('div.stButton > button'));
            for(const btn of buttons){
                const txt = (btn.innerText || btn.textContent || '').trim();
                if(txt.startsWith('🚀 UPLOAD & PROCESS')){
                    // set id so existing CSS can apply
                    btn.id = 'upload_process_btn';
                    // apply inline styles (stronger than external CSS)
                    btn.style.backgroundColor = '#40de1d';
                    btn.style.color = '#ffffff';
                    btn.style.border = 'none';
                    btn.style.borderRadius = '6px';
                    btn.style.padding = '0.6rem 1.2rem';
                    btn.style.fontWeight = '600';
                    btn.style.cursor = 'pointer';
                    return true;
                }
            }
        }catch(e){console && console.warn && console.warn('styleUploadProcessButton error', e)}
        return false;
    }
    setTimeout(styleUploadProcessButton, 50);
    const __stylerInterval = setInterval(styleUploadProcessButton, 300);
    setTimeout(()=> clearInterval(__stylerInterval), 5000);
    </script>
    """,
    unsafe_allow_html=True,
)

# === UPLOAD STATUS ===
if st.session_state.resumes_uploaded and st.session_state.processor.resumes:
    st.markdown('<div class="upload-stats">', unsafe_allow_html=True)
    col_stats1, col_stats2 = st.columns(2)
    
    with col_stats1:
        st.metric(
            "Total PDFs Uploaded",
            len(st.session_state.processor.resumes)
        )
    
    with col_stats2:
        total_pages = sum(r['pages'] for r in st.session_state.processor.resumes)
        st.metric("Total Pages", total_pages)
    
    st.markdown("**Uploaded Files:**")
    for resume in st.session_state.processor.resumes:
        st.write(f"• {resume['filename']} ({resume['pages']} pages)")
    
    st.markdown('</div>', unsafe_allow_html=True)

# === SEARCH RESULTS ===
if search_query and st.session_state.resumes_uploaded:
    with st.spinner("Searching..."):
        search_results = st.session_state.processor.search_resumes(search_query)
    
    if search_results:
        st.success(f"✅ Found {len(search_results)} matching resume(s)")
        
        for result in search_results:
            with st.container():
                st.markdown(f'<div class="search-result">', unsafe_allow_html=True)
                
                col_file1, col_file2 = st.columns([4, 1])
                with col_file1:
                    st.markdown(f"**📄 {result['filename']}** ({result['pages']} pages)")
                with col_file2:
                    st.download_button(
                        label="📥 Download",
                        data=result['file'].getvalue(),
                        file_name=result['filename'],
                        use_container_width=True
                    )
                
                st.markdown("**📋 Matching Snippets:**")
                for i, snippet in enumerate(result['matches'][:3], 1):
                    st.markdown(f"{i}. {snippet}", unsafe_allow_html=True)
                
                st.markdown('</div>', unsafe_allow_html=True)
    else:
        st.info("❌ No resumes match this keyword. Try different terms or check spelling.")
