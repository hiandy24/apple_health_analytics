import xml.etree.ElementTree as ET
import pandas as pd
import os
import uuid
from datetime import datetime
from typing import List, Dict
from pathlib import Path
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt

class HealthDataAnalyzer:
    """
    Apple Health data parsing and analysis service
    """
    
    def __init__(self, xml_file_path: str):
        """
        Initialize analyzer
        
        Args:
            xml_file_path: Path to export.xml file
        """
        self.xml_file_path = xml_file_path
        self.root = None
        self.task_id = str(uuid.uuid4())
        
    def load_xml_data(self) -> bool:
        """
        Load and parse XML file
        
        Returns:
            bool: Success or failure
        """
        try:
            if not os.path.exists(self.xml_file_path):
                print(f"Error: File {self.xml_file_path} does not exist!")
                return False
            
            print(f"Loading XML data: {self.xml_file_path}")
            tree = ET.parse(self.xml_file_path)
            self.root = tree.getroot()
            print("XML file loaded successfully!")
            return True
        except ET.ParseError as e:
            print(f"Error parsing XML file: {e}")
            return False
        except Exception as e:
            print(f"Error loading XML file: {e}")
            return False
    
    def get_all_record_types(self) -> List[str]:
        """
        Get all available record types
        
        Returns:
            List[str]: List of record types
        """
        if not self.root:
            if not self.load_xml_data():
                return []
        
        record_types = set()
        for record in self.root.findall('.//Record'):
            record_type = record.get('type')
            if record_type:
                record_types.add(record_type)
                
        return sorted(list(record_types))
    
    def parse_health_data(self, record_type: str) -> pd.DataFrame:
        """
        Parse health data of the specified type
        
        Args:
            record_type: Record type
            
        Returns:
            pandas.DataFrame: DataFrame containing dates and values
        """
        if not self.root:
            print("XML data not loaded, please call load_xml_data() first")
            return pd.DataFrame()
        
        print(f"Parsing {record_type}...")
        dates = []
        values = []
        
        for record in self.root.findall('.//Record'):
            if record.get('type') == record_type:
                try:
                    value = float(record.get('value'))
                    end_date_str = record.get('endDate')
                    if end_date_str:
                        date = datetime.strptime(end_date_str, '%Y-%m-%d %H:%M:%S %z')
                        dates.append(date)
                        values.append(value)
                except (ValueError, TypeError):
                    continue
        
        print(f"Found {len(dates)} records")
        return pd.DataFrame({'date': dates, 'value': values})
    
    def aggregate_by_day(self, df: pd.DataFrame, aggregation_method: str = 'sum') -> pd.DataFrame:
        """
        Aggregate health data by day
        
        Args:
            df: DataFrame containing dates and values
            aggregation_method: Aggregation method ('sum', 'mean', 'max', 'min', 'last')
            
        Returns:
            pandas.DataFrame: Daily aggregated data
        """
        if len(df) == 0:
            print("No data to aggregate")
            return pd.DataFrame()
        
        # Group by date and apply aggregation method
        daily_data = df.groupby(df['date'].dt.date)['value'].agg(aggregation_method)
        
        print(f"Aggregated data for {len(daily_data)} days using {aggregation_method} method")
        return daily_data
    
    def export_to_csv(self, daily_data: pd.Series, record_type: str, output_dir: str) -> str:
        """
        Export daily aggregated data to CSV file
        
        Args:
            daily_data: Daily aggregated data
            record_type: Record type
            output_dir: Output directory
            
        Returns:
            str: CSV file path
        """
        # Create output directory
        os.makedirs(output_dir, exist_ok=True)
        
        # Create file name
        clean_type = record_type.replace('HKQuantityTypeIdentifier', '').replace('HKCategoryTypeIdentifier', '')
        csv_filename = f"{clean_type.lower()}_data_{self.task_id}.csv"
        csv_path = os.path.join(output_dir, csv_filename)
        
        # Export to CSV
        daily_data.to_csv(csv_path, header=True)
        print(f"Daily data exported to: {csv_path}")
        
        return csv_path
    
    def plot_daily_data(self, daily_data: pd.Series, record_type: str, output_dir: str) -> str:
        """
        Create and save a trend analysis plot of daily health data
        
        Args:
            daily_data: Daily aggregated data
            record_type: Record type
            output_dir: Output directory
            
        Returns:
            str: PNG image path
        """
        if len(daily_data) == 0:
            print("No data to plot")
            return ""
        
        # Create filename
        clean_type = record_type.replace('HKQuantityTypeIdentifier', '').replace('HKCategoryTypeIdentifier', '')
        plot_filename = f"{clean_type.lower()}_plot_{self.task_id}.png"
        plot_path = os.path.join(output_dir, plot_filename)
        
        # Create chart with subplots
        fig, ax = plt.subplots(figsize=(15, 8))
        
        # Get original data points
        x_original = pd.to_datetime(daily_data.index)
        y_original = daily_data.values
        
        # Plot original daily data
        ax.plot(x_original, y_original, 'o', markersize=2, alpha=0.3, color='lightblue', label='Daily Data')
        
        # Convert to DataFrame for resampling
        df = pd.DataFrame({'value': y_original}, index=x_original)
        df.index = pd.to_datetime(df.index)
        
        # Calculate and plot weekly averages
        weekly_avg = df.resample('W').mean()
        ax.plot(weekly_avg.index, weekly_avg['value'], '-', linewidth=2, color='blue', label='Weekly Average')
        
        # Calculate and plot monthly averages
        monthly_avg = df.resample('M').mean()
        ax.plot(monthly_avg.index, monthly_avg['value'], '-', linewidth=2.5, color='green', label='Monthly Average')
        
        # Calculate and plot yearly averages (if we have enough data)
        if len(df) > 365:
            yearly_avg = df.resample('Y').mean()
            ax.plot(yearly_avg.index, yearly_avg['value'], '-', linewidth=3, color='red', label='Yearly Average')
        
        # Formatting
        ax.set_title(f'{clean_type} Trend Analysis', fontsize=16)
        ax.set_xlabel('Date', fontsize=12)
        ax.set_ylabel(clean_type, fontsize=12)
        ax.grid(True, alpha=0.3)
        ax.legend(loc='upper left', fontsize=10)
        
        # Rotate x-axis labels for better readability
        plt.setp(ax.xaxis.get_majorticklabels(), rotation=45, ha='right')
        
        plt.tight_layout()
        
        # Save plot
        plt.savefig(plot_path, dpi=150, bbox_inches='tight')
        plt.close()
        
        print(f"Trend analysis plot saved to: {plot_path}")
        return plot_path
    
    def analyze_metric(self, record_type: str, aggregation_method: str = 'sum', output_dir: str = "outputs") -> Dict:
        """
        Complete pipeline to analyze the specified health metric
        
        Args:
            record_type: Record type
            aggregation_method: Aggregation method
            output_dir: Output directory
            
        Returns:
            Dict: Dictionary containing file paths and summary
        """
        # Load XML data
        if not self.load_xml_data():
            return {"error": "Unable to load XML data"}
        
        # Parse data
        df = self.parse_health_data(record_type)
        
        # Check if data was found
        if len(df) == 0:
            return {"error": f"No data found for {record_type} in the exported file"}
        
        # Aggregate by day
        daily_data = self.aggregate_by_day(df, aggregation_method)
        
        # Export to CSV
        csv_path = self.export_to_csv(daily_data, record_type, output_dir)
        
        # Generate trend plot
        plot_path = self.plot_daily_data(daily_data, record_type, output_dir)
        
        # Generate summary
        summary = {}
        if len(daily_data) > 0:
            summary = {
                "date_range": f"{daily_data.index.min()} to {daily_data.index.max()}",
                "total_days": len(daily_data),
                "total_value": round(daily_data.sum(), 2),
                "average_per_day": round(daily_data.mean(), 2),
                "maximum_value": round(daily_data.max(), 2),
                "maximum_date": str(daily_data.idxmax()),
                "minimum_value": round(daily_data.min(), 2),
                "minimum_date": str(daily_data.idxmin())
            }
        
        return {
            "task_id": self.task_id,
            "record_type": record_type,
            "csv_path": csv_path,
            "plot_path": plot_path,
            "summary": summary
        }