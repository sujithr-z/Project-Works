import numpy as np
import matplotlib.pyplot as plt

def main():
    x = np.array([0,255,128,64])
    y = np.array([255,0,64,128])
    z = x + y
    z = z.reshape(2,2)
    image = x.reshape(2,2)
    print(f"image matrix : \n {image}")
    plt.imshow(image, cmap='gray', vmin=0, vmax=255)
    plt.axis('off')
    plt.show()
    image_2 = y.reshape(2,2)
    print(f"image 3 matrix : \n {image_2}")
    plt.imshow(image_2,cmap='gray',vmin=0,vmax=255)
    plt.axis('off')
    plt.show()
    print(f"image 3 matrix {z}")
    plt.imshow(z,cmap='gray',vmin=0,vmax=255)
    plt.axis('off')
    plt.show()

def vector_space_1():
    x = np.array([100,200,300,400])
    y = np.array([200,100,300,400])
    z = x + y
    z = z.reshape(2,2)
    image = x.reshape(2,2)
    print(f"image matrix : \n {image}")
    if np.all((z>0)&(z<255)):
        print('still inside the space')
    else:
        print('outside the space')
    plt.imshow(image, cmap='gray', vmin=0, vmax=255)
    plt.axis('off')
    plt.show()

def scalar_multiplication():
    x = np.array([0, 255, 128, 64])
    y = 2 * x
    z = y.reshape(2,2)
    image = y.reshape(2,2)
    print(f"image matrix : \n {image}")
    if np.all((z>0)&(z<255)):
        print('still inside the space')
    else:
        print('outside the space')
    plt.imshow(image, cmap='gray')
    plt.axis('off')
    plt.show()

