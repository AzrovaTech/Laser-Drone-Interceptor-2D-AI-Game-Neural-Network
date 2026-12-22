import math
from pathlib import Path
from safetensors.numpy import load_file
from data import Data
import neural_network

my_data = Data()

width = 1366
height = 768

def sigmoid_function(z):
    return 1 / (1 + math.exp(-z))

def predict(data):
    activations = []
    activations.append(data)
    neural_network.weights
    model_path = Path(__file__).resolve().parent / 'model.safetensors'
    model = load_file(str(model_path))
    weights = []
    bias = []
    layer_count = int(model['layer_count'].flatten().tolist()[0])
    for layer in range(layer_count):
        weights.append(model[f'weights_{layer}'].tolist())
        bias.append(model[f'bias_{layer}'].tolist())
    activations = []
    inputs = []
    for i in range(5):
        for j in range(2):
            divide = width
            if j == 1:
                divide = height
            inputs.append(data[i][j] / divide)
            
    activations.append(inputs)

    for layer in range(len(weights)):
        current_activations = []
        for neural in range(len(weights[layer])):
            z = bias[layer][neural]
            for wire in range(len(weights[layer][neural])):
                z += weights[layer][neural][wire] * activations[layer][wire]
            a = sigmoid_function(z)
            current_activations.append(a)
        activations.append(current_activations)
    result = [activations[-1][0] * width, activations[-1][1] * height]
    print(result)
    return result

def retrain():
    neural_network.train()
    
        
