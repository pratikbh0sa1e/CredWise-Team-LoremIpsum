"""
Financial Assistant Tools
Feature: F015 - AI Financial Assistant

Simple, clean tools that return strings for LLM consumption.
"""
import logging
from typing import Optional
from langchain_core.tools import tool
from langchain_community.tools import DuckDuckGoSearchRun

logger = logging.getLogger(__name__)


@tool
def emi_calculator(principal: float, annual_rate: float, tenure_months: int) -> str:
    """
    Calculate EMI for a loan.
    
    Args:
        principal: Loan amount in INR
        annual_rate: Annual interest rate (e.g., 10.5 for 10.5%)
        tenure_months: Loan tenure in months
    
    Returns:
        EMI calculation result as formatted text.
    """
    if principal <= 0 or annual_rate < 0 or tenure_months <= 0:
        return "Invalid input. Please provide positive values for principal, rate, and tenure."
    
    monthly_rate = annual_rate / (12 * 100)
    
    if monthly_rate == 0:
        emi = principal / tenure_months
    else:
        emi = principal * monthly_rate * (1 + monthly_rate) ** tenure_months / ((1 + monthly_rate) ** tenure_months - 1)
    
    total_payment = emi * tenure_months
    total_interest = total_payment - principal
    
    return f"""EMI Calculation:
• Principal: ₹{principal:,.2f}
• Interest Rate: {annual_rate}% per annum
• Tenure: {tenure_months} months
• Monthly EMI: ₹{emi:,.2f}
• Total Interest: ₹{total_interest:,.2f}
• Total Payment: ₹{total_payment:,.2f}"""


@tool
def loan_info(loan_type: str) -> str:
    """
    Get information about different loan types in India.
    
    Args:
        loan_type: Type of loan (personal, home, education, vehicle, business, gold)
    
    Returns:
        Loan information as formatted text.
    """
    loan_data = {
        "personal": """**Personal Loan**
• Interest: 10.5% - 24%
• Tenure: 1-5 years
• Max Amount: Up to ₹40 lakhs
• No collateral required
• Quick disbursement, minimal documentation""",
        
        "home": """**Home Loan**
• Interest: 8.5% - 10.5%
• Tenure: 5-30 years
• Max Amount: Up to ₹5 crores (80-90% of property)
• Tax benefits under Section 80C & 24
• Consider balance transfer for better rates""",
        
        "education": """**Education Loan**
• Interest: 8.5% - 15%
• Tenure: 5-15 years
• Max Amount: Up to ₹1.5 crores (abroad)
• Moratorium during study period
• Tax benefits under Section 80E""",
        
        "vehicle": """**Vehicle Loan**
• Interest: 7% - 14%
• Tenure: 1-7 years
• Up to 100% on-road financing
• Vehicle serves as collateral
• Quick approval process""",
        
        "business": """**Business Loan**
• Interest: 14% - 24%
• Tenure: 1-7 years
• Up to ₹50 lakhs unsecured
• Check MUDRA loans for small businesses
• 2+ years business vintage required""",
        
        "gold": """**Gold Loan**
• Interest: 7% - 12%
• Tenure: 3 months - 3 years
• Up to 75% of gold value
• No credit score needed
• Quick disbursement"""
    }
    
    loan_type_lower = loan_type.lower().strip()
    if loan_type_lower in loan_data:
        return loan_data[loan_type_lower]
    else:
        return f"Unknown loan type: {loan_type}. Available types: personal, home, education, vehicle, business, gold."


@tool
def credit_guidance(query: str) -> str:
    """
    Get guidance about credit scores and improvement tips.
    
    Args:
        query: Question about credit scores
    
    Returns:
        Credit guidance as formatted text.
    """
    return """**Credit Score Guide**

Score Ranges:
• 750-900: Excellent (best rates)
• 700-749: Good (most loans approved)
• 650-699: Fair (higher rates)
• Below 650: Needs improvement

Key Factors:
1. Payment History (35%) - Pay on time
2. Credit Utilization (30%) - Keep below 30%
3. Credit Age (15%) - Keep old accounts open
4. Credit Mix (10%) - Have variety
5. Hard Inquiries (10%) - Limit applications

Quick Tips to Improve:
• Set up autopay for all bills
• Reduce credit card balances
• Don't close old credit cards
• Check report for errors regularly"""


@tool
def web_search(query: str) -> str:
    """
    Search the web for current financial news and information.
    
    Args:
        query: Search query for financial information
    
    Returns:
        Search results as text.
    """
    try:
        search = DuckDuckGoSearchRun()
        results = search.run(f"{query} India finance")
        return results[:2000]  # Limit response size
    except Exception as e:
        logger.error(f"Web search error: {e}")
        return "Search temporarily unavailable. Please try again later."


@tool
async def financial_rag_tool(query: str, user_id: str = "demo-user-1") -> str:
    """
    Retrieve information from uploaded financial documents.
    Use this when the user asks about the content of their documents.
    
    Args:
        query: Question about the document content
        user_id: User ID to filter documents
    
    Returns:
        Relevant document content or error message.
    """
    try:
        from .rag_pipeline import rag_pipeline
        
        result = await rag_pipeline.query(query, user_id=user_id)
        
        if result.get("found"):
            return result.get("context", "No content found.")
        else:
            return "No relevant information found in your documents. Please upload a document first."
            
    except Exception as e:
        logger.error(f"RAG tool error: {e}")
        return f"I couldn't access your documents. Error: {str(e)}"


@tool
async def list_docs(user_id: str = "demo-user-1") -> str:
    """
    List all documents uploaded by the user.
    Use this when the user asks what documents they have uploaded or if they uploaded anything.
    
    Args:
        user_id: User ID to check documents for
        
    Returns:
        List of filenames or a message stating no documents were found.
    """
    try:
        from .storage import storage
        docs = await storage.get_user_documents(user_id)
        
        if not docs:
            return "You haven't uploaded any documents yet."
            
        doc_list = "\n".join([f"• {doc['filename']} (Uploaded: {doc['upload_date'].strftime('%Y-%m-%d')})" for doc in docs])
        return f"You have uploaded the following documents:\n{doc_list}"
        
    except Exception as e:
        logger.error(f"List docs error: {e}")
        return "I couldn't retrieve your document list."


# Export all tools as a list
tools = [
    emi_calculator,
    loan_info,
    credit_guidance,
    web_search,
    financial_rag_tool,
    list_docs
]
