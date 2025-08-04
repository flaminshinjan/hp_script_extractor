"""
Data Analysis Script for Partner Directory Data
Combines and analyzes data from all scraped partner directories
"""
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path
from collections import Counter
import re
from utils import setup_logging
from config import DATA_DIR, WEBSITES

def load_all_data():
    """Load data from all CSV files"""
    logger = setup_logging("data_analysis")
    all_data = []
    
    for scraper_name, config in WEBSITES.items():
        csv_file = DATA_DIR / config['output_file']
        
        if csv_file.exists():
            try:
                df = pd.read_csv(csv_file)
                logger.info(f"Loaded {len(df)} records from {scraper_name}")
                all_data.append(df)
            except Exception as e:
                logger.error(f"Error loading {csv_file}: {e}")
        else:
            logger.warning(f"File not found: {csv_file}")
    
    if all_data:
        combined_df = pd.concat(all_data, ignore_index=True)
        logger.info(f"Combined dataset: {len(combined_df)} total records")
        return combined_df
    else:
        logger.error("No data files found")
        return pd.DataFrame()

def clean_and_analyze_data(df):
    """Clean and analyze the combined dataset"""
    logger = setup_logging("data_analysis")
    
    if df.empty:
        logger.error("No data to analyze")
        return
    
    # Basic statistics
    print("📊 PARTNER DIRECTORY ANALYSIS")
    print("=" * 50)
    
    print(f"Total Partners: {len(df)}")
    print(f"Data Sources: {df['source'].nunique()}")
    print(f"Unique Partners: {df['name'].nunique()}")
    
    # Source breakdown
    print("\n📈 Partners by Source:")
    source_counts = df['source'].value_counts()
    for source, count in source_counts.items():
        print(f"  {source}: {count}")
    
    # Data completeness
    print("\n📋 Data Completeness:")
    completeness = {}
    for column in df.columns:
        non_null_count = df[column].notna().sum()
        completeness[column] = (non_null_count / len(df)) * 100
        print(f"  {column}: {completeness[column]:.1f}% complete")
    
    # Location analysis
    if 'location' in df.columns:
        print("\n🌍 Geographic Distribution:")
        locations = df['location'].dropna()
        if not locations.empty:
            # Extract countries/regions from location strings
            location_counter = Counter()
            for location in locations:
                # Simple country extraction (you might want to improve this)
                location_clean = str(location).strip()
                if location_clean:
                    location_counter[location_clean] += 1
            
            top_locations = location_counter.most_common(10)
            for location, count in top_locations:
                print(f"  {location}: {count}")
    
    # Website analysis
    if 'website' in df.columns:
        websites_available = df['website'].notna().sum()
        print(f"\n🌐 Websites Available: {websites_available} ({websites_available/len(df)*100:.1f}%)")
    
    # Services analysis
    if 'services' in df.columns:
        print("\n🔧 Common Services/Keywords:")
        all_services = df['services'].dropna().str.lower()
        service_keywords = []
        
        for services_text in all_services:
            # Extract common service keywords
            keywords = re.findall(r'\b(?:implementation|consulting|migration|integration|support|training|development|managed|cloud|analytics|automation)\b', services_text)
            service_keywords.extend(keywords)
        
        if service_keywords:
            keyword_counter = Counter(service_keywords)
            top_keywords = keyword_counter.most_common(10)
            for keyword, count in top_keywords:
                print(f"  {keyword}: {count}")
    
    # Save cleaned combined data
    output_file = DATA_DIR / "combined_partners.csv"
    df.to_csv(output_file, index=False, encoding='utf-8')
    print(f"\n💾 Combined data saved to: {output_file}")
    
    return df

def create_visualizations(df):
    """Create visualizations of the data"""
    if df.empty:
        return
    
    try:
        # Set style
        plt.style.use('default')
        sns.set_palette("husl")
        
        fig, axes = plt.subplots(2, 2, figsize=(15, 12))
        fig.suptitle('Partner Directory Analysis', fontsize=16, fontweight='bold')
        
        # 1. Partners by source
        source_counts = df['source'].value_counts()
        axes[0, 0].pie(source_counts.values, labels=source_counts.index, autopct='%1.1f%%')
        axes[0, 0].set_title('Partners by Source')
        
        # 2. Data completeness
        completeness = {}
        for column in df.columns:
            if column != 'source':  # Skip source as it's always complete
                completeness[column] = (df[column].notna().sum() / len(df)) * 100
        
        comp_df = pd.DataFrame(list(completeness.items()), columns=['Field', 'Completeness'])
        comp_df = comp_df.sort_values('Completeness', ascending=True)
        
        axes[0, 1].barh(comp_df['Field'], comp_df['Completeness'])
        axes[0, 1].set_title('Data Completeness by Field')
        axes[0, 1].set_xlabel('Percentage Complete')
        
        # 3. Top locations (if available)
        if 'location' in df.columns:
            locations = df['location'].dropna().value_counts().head(10)
            if not locations.empty:
                axes[1, 0].bar(range(len(locations)), locations.values)
                axes[1, 0].set_title('Top 10 Locations')
                axes[1, 0].set_xticks(range(len(locations)))
                axes[1, 0].set_xticklabels(locations.index, rotation=45, ha='right')
                axes[1, 0].set_ylabel('Number of Partners')
        
        # 4. Description length distribution
        if 'description' in df.columns:
            desc_lengths = df['description'].dropna().str.len()
            if not desc_lengths.empty:
                axes[1, 1].hist(desc_lengths, bins=20, edgecolor='black', alpha=0.7)
                axes[1, 1].set_title('Description Length Distribution')
                axes[1, 1].set_xlabel('Description Length (characters)')
                axes[1, 1].set_ylabel('Frequency')
        
        plt.tight_layout()
        
        # Save plot
        plot_file = DATA_DIR / "partner_analysis.png"
        plt.savefig(plot_file, dpi=300, bbox_inches='tight')
        print(f"📊 Visualization saved to: {plot_file}")
        
        # Show plot (comment out if running headless)
        # plt.show()
        
    except Exception as e:
        print(f"Error creating visualizations: {e}")

def export_summary_report(df):
    """Export a summary report"""
    if df.empty:
        return
    
    report_file = DATA_DIR / "analysis_report.txt"
    
    with open(report_file, 'w', encoding='utf-8') as f:
        f.write("PARTNER DIRECTORY SCRAPING REPORT\n")
        f.write("=" * 50 + "\n\n")
        
        f.write(f"Generated: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
        
        f.write("SUMMARY STATISTICS\n")
        f.write("-" * 20 + "\n")
        f.write(f"Total Partners: {len(df)}\n")
        f.write(f"Unique Partners: {df['name'].nunique()}\n")
        f.write(f"Data Sources: {df['source'].nunique()}\n\n")
        
        f.write("BREAKDOWN BY SOURCE\n")
        f.write("-" * 20 + "\n")
        source_counts = df['source'].value_counts()
        for source, count in source_counts.items():
            f.write(f"{source}: {count} partners\n")
        f.write("\n")
        
        f.write("DATA QUALITY\n")
        f.write("-" * 20 + "\n")
        for column in df.columns:
            non_null = df[column].notna().sum()
            percentage = (non_null / len(df)) * 100
            f.write(f"{column}: {percentage:.1f}% complete ({non_null}/{len(df)})\n")
        f.write("\n")
        
        if 'website' in df.columns:
            websites_available = df['website'].notna().sum()
            f.write(f"Partners with websites: {websites_available} ({websites_available/len(df)*100:.1f}%)\n\n")
        
        # Top companies by data completeness
        f.write("TOP COMPANIES (by data completeness)\n")
        f.write("-" * 35 + "\n")
        
        # Calculate completeness score for each company
        df_copy = df.copy()
        score_columns = ['description', 'website', 'location']
        available_score_columns = [col for col in score_columns if col in df_copy.columns]
        
        if available_score_columns:
            for col in available_score_columns:
                df_copy[f'{col}_score'] = df_copy[col].notna().astype(int)
            
            score_cols = [f'{col}_score' for col in available_score_columns]
            df_copy['completeness_score'] = df_copy[score_cols].sum(axis=1)
            
            top_complete = df_copy.nlargest(10, 'completeness_score')[['name', 'source', 'completeness_score']]
            
            for _, row in top_complete.iterrows():
                f.write(f"{row['name']} ({row['source']}) - Score: {row['completeness_score']}/{len(available_score_columns)}\n")
    
    print(f"📄 Analysis report saved to: {report_file}")

def main():
    """Main analysis function"""
    print("🔍 Starting partner directory data analysis...\n")
    
    # Load all data
    df = load_all_data()
    
    if df.empty:
        print("❌ No data found. Please run the scrapers first.")
        return
    
    # Clean and analyze
    df_cleaned = clean_and_analyze_data(df)
    
    # Create visualizations
    print("\n📊 Creating visualizations...")
    create_visualizations(df_cleaned)
    
    # Export summary report
    print("\n📄 Generating summary report...")
    export_summary_report(df_cleaned)
    
    print("\n✅ Analysis complete! Check the data/ directory for outputs.")

if __name__ == "__main__":
    main()