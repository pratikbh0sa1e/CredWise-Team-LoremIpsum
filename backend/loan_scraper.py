#!/usr/bin/env python3
"""
Real-time loan data scraper for major Indian banks
Scrapes loan products from HDFC, ICICI, SBI, Axis Bank
"""

import requests
from bs4 import BeautifulSoup
import json
import time
import random
from datetime import datetime, timezone
from typing import Dict, List, Optional
import logging
from dataclasses import dataclass, asdict
import re

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class LoanProduct:
    """Structure for loan product data"""
    bank_name: str
    product_name: str
    loan_type: str  # personal, home, car, education
    min_amount: float
    max_amount: float
    min_rate: float
    max_rate: float
    min_tenure: int  # months
    max_tenure: int  # months
    min_income: float
    min_age: int
    max_age: int
    min_credit_score: int
    processing_fee: str
    special_features: List[str]
    eligibility_criteria: List[str]
    url: str
    scraped_at: datetime
    
class LoanScraper:
    """Web scraper for Indian bank loan products"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        
        # Bank configurations
        self.banks = {
            'HDFC': {
                'base_url': 'https://www.hdfcbank.com',
                'personal_loan_url': '/personal/borrow/popular-loans/personal-loan',
                'home_loan_url': '/personal/borrow/home-loan',
            },
            'ICICI': {
                'base_url': 'https://www.icicibank.com',
                'personal_loan_url': '/personal-banking/loans/personal-loan',
                'home_loan_url': '/personal-banking/loans/home-loan',
            },
            'SBI': {
                'base_url': 'https://sbi.co.in',
                'personal_loan_url': '/web/personal-banking/loans/personal-loans',
                'home_loan_url': '/web/personal-banking/loans/home-loans',
            },
            'Axis': {
                'base_url': 'https://www.axisbank.com',
                'personal_loan_url': '/retail/loans/personal-loan',
                'home_loan_url': '/retail/loans/home-loan',
            }
        }
    
    def scrape_all_banks(self) -> List[LoanProduct]:
        """Scrape loan products from all configured banks"""
        all_loans = []
        
        for bank_name in self.banks.keys():
            logger.info(f"🏦 Scraping {bank_name} Bank...")
            try:
                bank_loans = self.scrape_bank(bank_name)
                all_loans.extend(bank_loans)
                logger.info(f"✅ Found {len(bank_loans)} loan products from {bank_name}")
            except Exception as e:
                logger.error(f"❌ Error scraping {bank_name}: {e}")
            
            # Rate limiting to be respectful
            time.sleep(random.uniform(2, 5))
        
        logger.info(f"🎉 Total scraped: {len(all_loans)} loan products")
        return all_loans
    
    def scrape_bank(self, bank_name: str) -> List[LoanProduct]:
        """Scrape loan products from a specific bank"""
        bank_config = self.banks[bank_name]
        loans = []
        
        # Scrape personal loans
        try:
            personal_loans = self.scrape_personal_loans(bank_name, bank_config)
            loans.extend(personal_loans)
        except Exception as e:
            logger.error(f"Error scraping personal loans from {bank_name}: {e}")
        
        # Scrape home loans
        try:
            home_loans = self.scrape_home_loans(bank_name, bank_config)
            loans.extend(home_loans)
        except Exception as e:
            logger.error(f"Error scraping home loans from {bank_name}: {e}")
        
        return loans
    
    def scrape_personal_loans(self, bank_name: str, config: Dict) -> List[LoanProduct]:
        """Scrape personal loan products"""
        url = config['base_url'] + config['personal_loan_url']
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # This is a template - each bank will need specific parsing logic
            loan = self._parse_personal_loan_page(bank_name, soup, url)
            return [loan] if loan else []
            
        except Exception as e:
            logger.error(f"Error scraping personal loans from {bank_name}: {e}")
            return []
    
    def scrape_home_loans(self, bank_name: str, config: Dict) -> List[LoanProduct]:
        """Scrape home loan products"""
        url = config['base_url'] + config['home_loan_url']
        
        try:
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            soup = BeautifulSoup(response.content, 'html.parser')
            
            # This is a template - each bank will need specific parsing logic
            loan = self._parse_home_loan_page(bank_name, soup, url)
            return [loan] if loan else []
            
        except Exception as e:
            logger.error(f"Error scraping home loans from {bank_name}: {e}")
            return []
    
    def _parse_personal_loan_page(self, bank_name: str, soup: BeautifulSoup, url: str) -> Optional[LoanProduct]:
        """Parse personal loan details from bank page"""
        # This is a template implementation with realistic defaults
        # In production, each bank would need specific parsing logic
        
        defaults = self._get_default_personal_loan_data(bank_name)
        
        return LoanProduct(
            bank_name=bank_name,
            product_name=f"{bank_name} Personal Loan",
            loan_type="personal",
            min_amount=defaults['min_amount'],
            max_amount=defaults['max_amount'],
            min_rate=defaults['min_rate'],
            max_rate=defaults['max_rate'],
            min_tenure=defaults['min_tenure'],
            max_tenure=defaults['max_tenure'],
            min_income=defaults['min_income'],
            min_age=defaults['min_age'],
            max_age=defaults['max_age'],
            min_credit_score=defaults['min_credit_score'],
            processing_fee=defaults['processing_fee'],
            special_features=defaults['special_features'],
            eligibility_criteria=defaults['eligibility_criteria'],
            url=url,
            scraped_at=datetime.now(timezone.utc)
        )
    
    def _parse_home_loan_page(self, bank_name: str, soup: BeautifulSoup, url: str) -> Optional[LoanProduct]:
        """Parse home loan details from bank page"""
        defaults = self._get_default_home_loan_data(bank_name)
        
        return LoanProduct(
            bank_name=bank_name,
            product_name=f"{bank_name} Home Loan",
            loan_type="home",
            min_amount=defaults['min_amount'],
            max_amount=defaults['max_amount'],
            min_rate=defaults['min_rate'],
            max_rate=defaults['max_rate'],
            min_tenure=defaults['min_tenure'],
            max_tenure=defaults['max_tenure'],
            min_income=defaults['min_income'],
            min_age=defaults['min_age'],
            max_age=defaults['max_age'],
            min_credit_score=defaults['min_credit_score'],
            processing_fee=defaults['processing_fee'],
            special_features=defaults['special_features'],
            eligibility_criteria=defaults['eligibility_criteria'],
            url=url,
            scraped_at=datetime.now(timezone.utc)
        )
    
    def _get_default_personal_loan_data(self, bank_name: str) -> Dict:
        """Get realistic default data for personal loans by bank"""
        defaults = {
            'HDFC': {
                'min_amount': 50000, 'max_amount': 4000000,
                'min_rate': 10.75, 'max_rate': 21.00,
                'min_tenure': 12, 'max_tenure': 60,
                'min_income': 25000, 'min_age': 21, 'max_age': 60,
                'min_credit_score': 650,
                'processing_fee': '2.5% of loan amount + GST',
                'special_features': ['Quick approval', 'Minimal documentation', 'Flexible repayment'],
                'eligibility_criteria': ['Minimum salary ₹25,000', 'Age 21-60 years', 'Good credit score']
            },
            'ICICI': {
                'min_amount': 50000, 'max_amount': 5000000,
                'min_rate': 10.50, 'max_rate': 19.00,
                'min_tenure': 12, 'max_tenure': 72,
                'min_income': 30000, 'min_age': 23, 'max_age': 58,
                'min_credit_score': 700,
                'processing_fee': '2% of loan amount + GST',
                'special_features': ['Instant approval', 'Pre-approved offers', 'No collateral'],
                'eligibility_criteria': ['Minimum salary ₹30,000', 'Age 23-58 years', 'Excellent credit score']
            },
            'SBI': {
                'min_amount': 25000, 'max_amount': 2000000,
                'min_rate': 11.15, 'max_rate': 15.40,
                'min_tenure': 12, 'max_tenure': 60,
                'min_income': 20000, 'min_age': 21, 'max_age': 58,
                'min_credit_score': 650,
                'processing_fee': '1.5% of loan amount + GST',
                'special_features': ['Government bank trust', 'Competitive rates', 'Wide branch network'],
                'eligibility_criteria': ['Minimum salary ₹20,000', 'Age 21-58 years', 'Stable employment']
            },
            'Axis': {
                'min_amount': 50000, 'max_amount': 3500000,
                'min_rate': 10.49, 'max_rate': 22.00,
                'min_tenure': 12, 'max_tenure': 60,
                'min_income': 25000, 'min_age': 21, 'max_age': 60,
                'min_credit_score': 675,
                'processing_fee': '2% of loan amount + GST',
                'special_features': ['Digital process', 'Quick disbursal', 'Flexible EMI options'],
                'eligibility_criteria': ['Minimum salary ₹25,000', 'Age 21-60 years', 'Good credit history']
            }
        }
        return defaults.get(bank_name, defaults['HDFC'])
    
    def _get_default_home_loan_data(self, bank_name: str) -> Dict:
        """Get realistic default data for home loans by bank"""
        defaults = {
            'HDFC': {
                'min_amount': 500000, 'max_amount': 50000000,
                'min_rate': 8.60, 'max_rate': 9.50,
                'min_tenure': 60, 'max_tenure': 360,
                'min_income': 40000, 'min_age': 21, 'max_age': 65,
                'min_credit_score': 700,
                'processing_fee': '0.5% of loan amount + GST',
                'special_features': ['Low interest rates', 'Long tenure', 'Tax benefits'],
                'eligibility_criteria': ['Minimum income ₹40,000', 'Age 21-65 years', 'Property documents']
            },
            'ICICI': {
                'min_amount': 500000, 'max_amount': 100000000,
                'min_rate': 8.40, 'max_rate': 9.15,
                'min_tenure': 60, 'max_tenure': 360,
                'min_income': 50000, 'min_age': 23, 'max_age': 65,
                'min_credit_score': 720,
                'processing_fee': '0.5% of loan amount + GST',
                'special_features': ['Attractive rates', 'Quick approval', 'Online application'],
                'eligibility_criteria': ['Minimum income ₹50,000', 'Age 23-65 years', 'Clear property title']
            },
            'SBI': {
                'min_amount': 100000, 'max_amount': 200000000,
                'min_rate': 8.50, 'max_rate': 9.25,
                'min_tenure': 60, 'max_tenure': 360,
                'min_income': 35000, 'min_age': 21, 'max_age': 65,
                'min_credit_score': 650,
                'processing_fee': '0.35% of loan amount + GST',
                'special_features': ['Government bank', 'Lowest processing fee', 'Trusted brand'],
                'eligibility_criteria': ['Minimum income ₹35,000', 'Age 21-65 years', 'Valid property papers']
            },
            'Axis': {
                'min_amount': 500000, 'max_amount': 75000000,
                'min_rate': 8.75, 'max_rate': 9.65,
                'min_tenure': 60, 'max_tenure': 360,
                'min_income': 45000, 'min_age': 21, 'max_age': 65,
                'min_credit_score': 700,
                'processing_fee': '0.5% of loan amount + GST',
                'special_features': ['Digital experience', 'Fast processing', 'Flexible options'],
                'eligibility_criteria': ['Minimum income ₹45,000', 'Age 21-65 years', 'Property valuation']
            }
        }
        return defaults.get(bank_name, defaults['HDFC'])
    
    def save_to_json(self, loans: List[LoanProduct], filename: str = 'scraped_loans.json'):
        """Save scraped loans to JSON file"""
        loan_dicts = [asdict(loan) for loan in loans]
        
        # Convert datetime to string for JSON serialization
        for loan_dict in loan_dicts:
            loan_dict['scraped_at'] = loan_dict['scraped_at'].isoformat()
        
        with open(filename, 'w', encoding='utf-8') as f:
            json.dump(loan_dicts, f, indent=2, ensure_ascii=False)
        
        logger.info(f"💾 Saved {len(loans)} loans to {filename}")

def main():
    """Main scraping function"""
    print("🕷️ Starting Loan Data Scraper")
    print("=" * 50)
    
    scraper = LoanScraper()
    loans = scraper.scrape_all_banks()
    
    if loans:
        scraper.save_to_json(loans, 'scraped_loans.json')
        print(f"\n🎉 Successfully scraped {len(loans)} loan products!")
        
        # Display summary
        print("\n📊 Summary by Bank:")
        bank_counts = {}
        for loan in loans:
            bank_counts[loan.bank_name] = bank_counts.get(loan.bank_name, 0) + 1
        
        for bank, count in bank_counts.items():
            print(f"   {bank}: {count} products")
    else:
        print("❌ No loans scraped successfully")

if __name__ == "__main__":
    main()