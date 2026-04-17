#!/usr/bin/env python3
"""
Test specific question to verify strict context rule
"""

import sys
from pathlib import Path

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

from retrieval import retrieve_all_documents

def test_strict_context_rule():
    """Test strict context rule with unrelated question"""
    query = "What are some examples of surprising or non-clothing items that might be found stored inside a hallway cabinet"
    
    print("=" * 80)
    print(f"STUDENT QUESTION: {query}")
    print("=" * 80)
    
    # Step 1: Retrieve documents
    print("\n[1] Retrieving documents...")
    results = retrieve_all_documents(query, pdf_top_k=5, video_top_k=3)
    
    pdf_results = results.get('pdf_results', [])
    video_results = results.get('video_results', [])
    
    print(f"  PDF results: {len(pdf_results)}")
    print(f"  Video results: {len(video_results)}")
    
    # STRICT CONTEXT RULE: If no relevant context found, don't answer
    if not pdf_results and not video_results:
        print("\n❌ No relevant context found!")
        print("\nResponse:")
        print("-" * 80)
        print("I'm sorry, but I couldn't find any relevant information in your lesson materials to answer this question. Please try asking about topics that are covered in your current lessons.")
        print("-" * 80)
        return True  # Test passed
    else:
        print("\n⚠️  Found some results (this might not be relevant):")
        if pdf_results:
            for i, chunk in enumerate(pdf_results, 1):
                print(f"  PDF [{i}]: {chunk['source']['file']} - Score: {chunk['score']:.4f}")
        if video_results:
            for i, chunk in enumerate(video_results, 1):
                print(f"  Video [{i}]: {chunk['source']['video_title']} - Score: {chunk['score']:.4f}")
        return False  # Test failed - should not find relevant context


if __name__ == "__main__":
    print("\n🧪 Testing Strict Context Rule\n")
    
    passed = test_strict_context_rule()
    
    print("\n" + "=" * 80)
    if passed:
        print("✅ TEST PASSED: Strict context rule working correctly")
    else:
        print("❌ TEST FAILED: Found unexpected context for unrelated question")
    print("=" * 80)