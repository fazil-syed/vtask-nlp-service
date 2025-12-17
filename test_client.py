import grpc
import nlp_pb2
import nlp_pb2_grpc

def run():
    print("Connecting to gRPC server...")
    with grpc.insecure_channel('localhost:50051') as channel:
        stub = nlp_pb2_grpc.NLPServiceStub(channel)
        
        # Test Sentence 
        sentence = "tell me to make sure that I setup my laptop at 7pm"
        # sentence = "mark setting up my laptop as done" 
        print(f"Sending: '{sentence}'")
        
        try:
            response = stub.Extract(nlp_pb2.ExtractRequest(text=sentence))
            print("\n--- SUCCESS! Server Response ---")
            print(f"Intent:   {response.intent}")
            print(f"Time:     {response.time_iso}")
            print(f"Task:     {response.task}")
        except grpc.RpcError as e:
            print(f"!! RPC Failed !!: {e}")

if __name__ == '__main__':
    run()