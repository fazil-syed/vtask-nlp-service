
from concurrent import futures
from datetime import datetime
import re
import time
import sys
from typing import List
from dateparser.search import search_dates
import spacy
from transformers import pipeline
from config import AppSettings
import nlp_pb2
import nlp_pb2_grpc
from setup_logging import setup_logging
import grpc

try:
    CONFIG = AppSettings()
    logger = setup_logging(settings=CONFIG)
except Exception as e:
    sys.stderr.write(f"FATAL: Failed to load configuration: {e}\n")
    sys.exit(1)


class NLPServer(nlp_pb2_grpc.NLPServiceServicer):
    def __init__(self,intent_labels:List[str] =None):
        logger.info(f"Starting Server")
        
        # Load models
        logger.info(f"Loading base model")

        self.intent_labels = ["set reminder","mark as done"] if intent_labels is None else intent_labels
        self.classifier= pipeline("zero-shot-classification",model="facebook/bart-large-mnli")
        self.extractor = pipeline("question-answering",model='distilbert-base-cased-distilled-squad')

        logger.info(f"Loading Linguistic model")
        try:
            import en_core_web_sm
            self.nlp = en_core_web_sm.load()
        except ImportError:
            self.nlp = spacy.load("en_core_web_sm")

        logger.info("All Models Loaded! Service ready.")
        logger.debug(f"Server is using host: {CONFIG.HOST}, port: {CONFIG.PORT}")


    def _sanitize_text(self,text:str)->str:
        text = re.sub(r'(\d+|seven|six|eight|nine|ten|eleven|twelve)\s?o[\' ]?clock', r'\1:00', text, flags=re.IGNORECASE)
        
        # Remove filler words that confuse the model
        text = re.sub(r'\b(uh|um|like|actually|just|maybe)\b', '', text, flags=re.IGNORECASE)
        
        return " ".join(text.split())


    def _extract_intent(self,text:str)->str:
        intent_res = self.classifier(text,self.intent_labels)
        logger.info(f"Intent classification response for text : {text} - {intent_res}")
        intent = intent_res.get('labels')[0]
        return intent
    

    def _extract_task(self,text:str)->str:
        model_context = text
        task_extraction_question = "what is the task, that user wants to save or complete, do no include time am or pm if present in the input, the words such tell me or mark it"
        model_response = self.extractor(question=task_extraction_question,context=model_context)
        task,score = model_response.get('answer'),model_response.get('score')
        logger.info(f"Extracted {task} for text : {model_context} with score {score}")
        return task

    def _extract_time(self,text:str)->str:
        raw_text = text
        # configure settings for dateparser to consider future dates from current time
        settings = {
            'PREFER_DATES_FROM': 'future',
            'RELATIVE_BASE': datetime.now() 
        }
        possible_times = search_dates(text=raw_text,languages=['en'],settings=settings)
        time_iso = ""
        if possible_times:
            logger.info(f"Found possible times for the text: {text} - {possible_times}")
            best_match = possible_times[-1]
            time_iso = best_match[1].isoformat()
        else:
            logger.info(f"No possible times found for text {text}")
        return time_iso 

    def Extract(self,request:nlp_pb2.ExtractRequest,context:grpc.ServicerContext) ->nlp_pb2.ExtractResponse:
        start_time = time.time()
        raw_text = request.text

        logger.info(f"Starting data extraction for text : {raw_text} at time : {start_time}")
        #TODO sanitize the input before passing it to extraction functions
        sanitized_text = self._sanitize_text(text=raw_text)
        logger.info(f"Sanitized text from {raw_text} to {sanitized_text}")
        intent = self._extract_intent(text=sanitized_text)
        task = self._extract_task(text=sanitized_text)
        time_iso = self._extract_time(text=sanitized_text)
        duration = time.time() - start_time
        logger.info(f"Finished data extraction for text: {sanitized_text} in {duration}")
        return nlp_pb2.ExtractResponse(
            intent=intent,
            time_iso=time_iso,
            task=task
        )
    

def server():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    nlp_pb2_grpc.add_NLPServiceServicer_to_server(servicer=NLPServer(),server=server)
    server.add_insecure_port(f"{CONFIG.HOST}:{CONFIG.PORT}")
    server.start()
    logger.info(f"gRPC server running on {CONFIG.HOST}:{CONFIG.PORT}")
    server.wait_for_termination()


if __name__ == "__main__":
    server()
