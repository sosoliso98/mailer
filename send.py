#!/usr/bin/env python3
import smtplib
import configparser
import time
import sys
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.utils import formataddr
import html
import random

class MassMailer:
    def __init__(self, config_file='setup.ini'):
        self.config = configparser.ConfigParser()
        self.config.read(config_file, encoding='utf-8')
        self.load_settings()
        
    def load_settings(self):
        """Load configuration settings"""
        sender_config = self.config['SENDER']
        smtp_config = self.config['SMTP']
        mail_config = self.config['MAIL']
        
        self.sender_name = sender_config.get('sender_name', 'Sender')
        self.sender_email = sender_config.get('sender_email', 'noreply@example.com')
        self.reply_to = sender_config.get('reply_to', self.sender_email)
        self.subject = mail_config.get('subject', 'Important Message')
        
        self.smtp_host = smtp_config.get('smtp_host', 'localhost')
        self.smtp_port = smtp_config.getint('smtp_port', 25)
        self.smtp_user = smtp_config.get('smtp_user', '')
        self.smtp_pass = smtp_config.get('smtp_pass', '')
        
        self.batch_size = mail_config.getint('batch_size', 100)
        self.delay_seconds = mail_config.getfloat('delay_seconds', 1)
        
        print(f"Loaded config: {self.sender_name} <{self.sender_email}>")
        print(f"SMTP: {self.smtp_host}:{self.smtp_port}")
    
    def load_template(self):
        """Load HTML email template"""
        try:
            with open('message.html', 'r', encoding='utf-8') as f:
                return f.read()
        except FileNotFoundError:
            print("ERROR: message.html not found!")
            sys.exit(1)
    
    def load_leads(self):
        """Load email leads from leads.txt"""
        leads = []
        try:
            with open('leads.txt', 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line or line.startswith('#'):
                        continue
                    parts = line.split(',', 1)
                    if len(parts) >= 1:
                        email = parts[0].strip()
                        name = parts[1].strip() if len(parts) > 1 else 'Recipient'
                        if '@' in email:
                            leads.append((email, name))
                        else:
                            print(f"Warning: Invalid email on line {line_num}: {email}")
        except FileNotFoundError:
            print("ERROR: leads.txt not found!")
            sys.exit(1)
        
        print(f"Loaded {len(leads)} valid leads")
        return leads
    
    def personalize_template(self, template, email, name):
        """Personalize HTML template"""
        personalized = template.replace('{NAME}', html.escape(name))
        personalized = personalized.replace('{EMAIL}', html.escape(email))
        return personalized
    
    def create_email(self, to_email, to_name, html_content):
        """Create formatted email message"""
        msg = MIMEMultipart('alternative')
        msg['Subject'] = self.subject
        msg['From'] = formataddr((self.sender_name, self.sender_email))
        msg['To'] = formataddr((to_name, to_email))
        msg['Reply-To'] = self.reply_to
        
        # Add HTML body
        html_part = MIMEText(html_content, 'html')
        msg.attach(html_part)
        
        return msg
    
    def send_batch(self, smtp, emails):
        """Send batch of emails"""
        sent = 0
        failed = 0
        
        for to_email, to_name in emails:
            try:
                template = self.load_template()
                html_content = self.personalize_template(template, to_email, to_name)
                msg = self.create_email(to_email, to_name, html_content)
                
                smtp.send_message(msg)
                sent += 1
                print(f"✓ Sent to {to_name} <{to_email}> ({sent}/{len(emails)})")
                
                # Random delay to avoid rate limiting
                time.sleep(random.uniform(self.delay_seconds * 0.8, self.delay_seconds * 1.2))
                
            except Exception as e:
                failed += 1
                print(f"✗ Failed {to_name} <{to_email}>: {str(e)}")
        
        return sent, failed
    
    def run(self):
        """Main execution"""
        print("=== Mass Mailer Started ===")
        print(f"Sending from: {self.sender_name} <{self.sender_email}>")
        print(f"Subject: {self.subject}")
        
        # Load leads
        leads = self.load_leads()
        if not leads:
            print("No valid leads found. Exiting.")
            return
        
        total_sent = 0
        total_failed = 0
        
        try:
            # Connect to SMTP
            print(f"Connecting to SMTP {self.smtp_host}:{self.smtp_port}...")
            if self.smtp_user and self.smtp_pass:
                smtp = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=30)
                smtp.login(self.smtp_user, self.smtp_pass)
            else:
                smtp = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=30)
            
            # Process in batches
            for i in range(0, len(leads), self.batch_size):
                batch = leads[i:i + self.batch_size]
                print(f"\n--- Batch {i//self.batch_size + 1} ({len(batch)} emails) ---")
                
                sent, failed = self.send_batch(smtp, batch)
                total_sent += sent
                total_failed += failed
                
                print(f"Batch complete: {sent} sent, {failed} failed")
            
            smtp.quit()
            
        except KeyboardInterrupt:
            print("\n[!] Interrupted by user")
        except Exception as e:
            print(f"SMTP Error: {str(e)}")
        
        print(f"\n=== Complete ===")
        print(f"Total sent: {total_sent}")
        print(f"Total failed: {total_failed}")
        print(f"Success rate: {(total_sent/(total_sent+total_failed)*100):.1f}%" if total_sent+total_failed > 0 else "0%")

if __name__ == "__main__":
    mailer = MassMailer()
    mailer.run()